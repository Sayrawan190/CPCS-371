# Loopback validation measurements

A dash indicates an unavailable measurement. Wall time includes setup and shutdown.

| scenario | status | planned connections | generated connections | server ports | bytes per direction | expected payload bytes | generated payload bytes | captured connections | captured packets | skipped packets | captured payload bytes | output files | payload validation percent | wall seconds | capture cpu seconds |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| single | passed | 1 | 1 | 1 | 1024 | 2048 | 2048 | 1 | 10 | 0 | 2048 | 1 | 100.0 | 2.4248 | 0.4696 |
| five | passed | 5 | 5 | 1 | 10240 | 102400 | 102400 | 5 | 50 | 0 | 102400 | 5 | 100.0 | 2.4005 | 0.48 |
| ten | passed | 10 | 10 | 1 | 102400 | 2048000 | 2048000 | 10 | 580 | 0 | 2048000 | 10 | 100.0 | 7.5893 | 0.6046 |
| concurrent | passed | 10 | 10 | 1 | 102400 | 2048000 | 2048000 | 10 | 581 | 0 | 2048000 | 10 | 100.0 | 4.8047 | 0.5959 |
| multi-port | passed | 10 | 10 | 2 | 10240 | 204800 | 204800 | 10 | 100 | 0 | 204800 | 10 | 100.0 | 3.1286 | 0.5245 |
