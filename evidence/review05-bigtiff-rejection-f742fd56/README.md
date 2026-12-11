# BigTIFF return-value comparison

Compare one little-endian and one big-endian BigTIFF input in Native and the frozen product. Observe GCREATEFROMFILE return values, the completion marker and error output.

Native returned zero for both inputs and reached the completion marker. All four product environments recorded the same two return rows and output SHA, then exited normally. The Native harness forced termination after saving output, so no natural-exit claim is made.

Native saved a log containing the completion marker. The harness terminated the process.
