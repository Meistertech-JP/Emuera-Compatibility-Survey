"""Observe three phases of an unchanged Native graphics fixture."""

import argparse
import ctypes as ct
from ctypes import wintypes as w
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import sys
import time


SURVEY = Path(__file__).resolve().parents[1]
SOURCE = SURVEY / 'evidence/graphics-gui-observations-20261117'
CASE_PHASE = {'gui-background-clear-01': 'GUI_PHASE', 'gui-sprite-position-01': 'POSITION_PHASE'}
NATIVE_SHA = '14cf28c137c6b76396c4d02fcb23ba6a31132301ce1fe0fcbab8c9f1c29d8964'
EXE = 'Emuera1824+v24.exe'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def utc():
    return datetime.now(timezone.utc).isoformat()


def color_counts(raw):
    assert raw[:2] == b'BM' and struct.unpack_from('<H', raw, 28)[0] == 32
    start = struct.unpack_from('<I', raw, 10)[0]
    width, height = struct.unpack_from('<ii', raw, 18)
    pixels = memoryview(raw)[start:]
    assert width > 0 and height > 0 and len(pixels) == width * height * 4
    colors = [(pixels[i], pixels[i + 1], pixels[i + 2]) for i in range(0, len(pixels), 4)]
    red = [index for index, color in enumerate(colors) if color == (0, 0, 255)]
    result = {'red_pixels': len(red), 'green_pixels': colors.count((0, 255, 0))}
    if red:
        xs = [index % width for index in red]
        ys = [height - 1 - index // width for index in red]
        result['red_bbox_xyxy_inclusive'] = [min(xs), min(ys), max(xs), max(ys)]
    return result


def observe(desk, desktop_name, pid, process, work, phases):
    user = ct.WinDLL('user32', use_last_error=True)
    kernel = ct.WinDLL('kernel32', use_last_error=True)
    visitor = ct.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)
    user.EnumDesktopWindows.argtypes = [w.HANDLE, visitor, w.LPARAM]
    user.EnumChildWindows.argtypes = [w.HWND, visitor, w.LPARAM]
    user.GetWindowThreadProcessId.argtypes = [w.HWND, ct.POINTER(w.DWORD)]
    user.GetClassNameW.argtypes = [w.HWND, w.LPWSTR, ct.c_int]
    user.SendMessageTimeoutW.argtypes = [w.HWND, w.UINT, w.WPARAM, w.LPARAM,
                                        w.UINT, w.UINT, ct.POINTER(ct.c_size_t)]
    user.SendMessageTimeoutW.restype = w.LPARAM
    user.PostMessageW.argtypes = [w.HWND, w.UINT, w.WPARAM, w.LPARAM]
    user.PostMessageW.restype = w.BOOL
    kernel.WaitForSingleObject.argtypes = [w.HANDLE, w.DWORD]
    kernel.WaitForSingleObject.restype = w.DWORD

    def owns(window):
        owner = w.DWORD()
        user.GetWindowThreadProcessId(window, ct.byref(owner))
        return owner.value == pid

    def alive():
        return kernel.WaitForSingleObject(process, 0) == 0x102

    def owned_windows():
        parents, editors = [], []

        @visitor
        def parent(window, _):
            if owns(window):
                parents.append(window)
            return True

        for_parent = None

        @visitor
        def child(window, _):
            class_name = ct.create_unicode_buffer(256)
            user.GetClassNameW(window, class_name, len(class_name))
            if owns(window) and 'RICHEDIT' in class_name.value.upper():
                editors.append((for_parent, window))
            return True

        if not user.EnumDesktopWindows(desk, parent, 0):
            raise RuntimeError('Cannot enumerate the isolated desktop')
        for for_parent in parents:
            user.EnumChildWindows(for_parent, child, 0)
        pair, = editors
        if not all(owns(window) for window in pair):
            raise RuntimeError('The selected windows do not belong to the launched Native process')
        return pair

    log = work / 'emuera.log'
    result = {'input_sent': False, 'phases': [], 'input_delivery': 'Owned RichEdit messages on isolated desktop'}
    for phase in phases:
        end = time.monotonic() + 8
        while alive() and time.monotonic() < end:
            if log.is_file():
                raw = log.read_bytes()
                if phase in raw.decode('utf-16').splitlines():
                    break
            time.sleep(.08)
        else:
            raise RuntimeError(f'No output marker for {phase}')
        parent, editor = owned_windows()
        before = utc()
        crop = work / (phase.lower() + '.bmp')
        subprocess.run([sys.executable, '-B', str(SURVEY / 'harness/capture_crop.py'),
                        desktop_name, str(parent), str(pid), str(crop)],
                       check=True, capture_output=True, timeout=8)
        after = utc()
        if not alive() or not owns(editor) or log.read_bytes() != raw:
            raise RuntimeError(f'Run changed before capture finished for {phase}')
        (work / (phase.lower() + '.log')).write_bytes(raw)
        pixels = crop.read_bytes()
        data = ct.create_unicode_buffer('0')
        reply = ct.c_size_t()
        if not user.SendMessageTimeoutW(editor, 0x000C, 0, ct.cast(data, ct.c_void_p).value,
                                        2, 3000, ct.byref(reply)) or not reply.value:
            raise RuntimeError(f'Owned input field did not accept text after {phase}')
        if not owns(editor) or not alive():
            raise RuntimeError('The launched process or its input field has changed')
        if not user.PostMessageW(editor, 0x0100, 13, 0x001C0001):
            raise RuntimeError('Enter key-down did not reach the owned input field')
        if not user.PostMessageW(editor, 0x0101, 13, 0xC01C0001):
            raise RuntimeError('Enter key-up did not reach the owned input field')
        result['input_sent'] = True
        result['phases'].append({
            'marker': phase, 'capture_started_utc': before, 'capture_finished_utc': after,
            'crop': crop.name, 'crop_sha256': sha(pixels), 'log_sha256': sha(raw),
            'counts': color_counts(pixels), 'input': 0,
        })
    return result


def replay(output, case, native_exe, lock_dir):
    import harness
    import native

    manifest = json.loads((SOURCE / 'manifest.json').read_bytes())
    files = {row['path']: row for row in manifest['files']}
    inputs = {}
    for name in ('ERB/SEARCHBOUND01.ERB', 'emuera.config'):
        path = f'cases/{case}/{name}'
        raw = (SOURCE / path).read_bytes()
        if sha(raw) != files[path]['sha256']:
            raise ValueError(f'Fixture digest mismatch: {name}')
        inputs[name] = raw
    exe = native_exe.read_bytes()
    if sha(exe) != NATIVE_SHA:
        raise ValueError('Native executable does not match the pinned Emuera1824+v24 digest')
    output.mkdir()
    (output / 'CSV').mkdir()
    for key, data in {**inputs, EXE: exe}.items():
        path = output / key
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    phases = [f'{CASE_PHASE[case]}_{step}' for step in range(1, 4)]
    with harness.shared_lock(lock_dir) as nonce:
        if harness.wait_for_native_absence():
            raise RuntimeError('An existing Emuera process is present')
        harness.check_lock(lock_dir, nonce)
        result = native.run(output / EXE, output, timeout=8,
                            observe=lambda *args: observe(*args, output, phases))
        if harness.wait_for_native_absence():
            raise RuntimeError('An Emuera process remains after the isolated replay')
        if any((output / name).read_bytes() != raw for name, raw in inputs.items()):
            raise RuntimeError('A copied fixture input changed during the replay')
    result['case_id'] = case
    result['fixture_hashes'] = {name: sha(raw) for name, raw in inputs.items()}
    result['engine_sha256'] = NATIVE_SHA
    (output / 'result.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(result))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('case', choices=sorted(CASE_PHASE))
    parser.add_argument('--native', type=Path, required=True)
    parser.add_argument('--lock-dir', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    replay(args.out.resolve(), args.case, args.native.resolve(), args.lock_dir.resolve())
