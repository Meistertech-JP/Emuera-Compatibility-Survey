# Standard WMF oblique opaque backgrounds: 19 conditions

Nineteen standard-WMF opaque-background conditions with oblique text: fifteen trailing-background cases and four signed-offset cases. Compare import return values, dimensions and every pixel. Separate from the existing 30-condition 45-degree transparent-text case.

Windows CPython and PyPy match Native in all nineteen conditions. Both Linux runtimes retain full-image differences that include substitute-font rasterization. This does not claim background-only pixel agreement; the existing 45-degree text-raster residual is unchanged.

Native fixtures are retained as fifteen opaque-tail and four signed-offset conditions. Both Windows runtimes match all nineteen; Linux full-image differences are retained and are not described as background-only agreement. A separate 45-degree text test still shows pixel differences.
