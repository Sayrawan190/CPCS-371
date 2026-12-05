# Loopback validation measurements

A dash indicates an unavailable measurement. Wall time includes setup and shutdown.

| scenario | status | planned connections | generated connections | server ports | bytes per direction | expected payload bytes | generated payload bytes | captured connections | captured packets | skipped packets | captured payload bytes | output files | payload validation percent | wall seconds | capture cpu seconds |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| single | passed | 1 | 1 | 1 | 1024 | 2048 | 2048 | 1 | 10 | 0 | 2048 | 1 | 100.0 | 2.7019 | 0.4692 |
| five | passed | 5 | 5 | 1 | 10240 | 102400 | 102400 | 5 | 50 | 0 | 102400 | 5 | 100.0 | 2.5207 | 0.4885 |
| ten | validation_failed | 10 | 10 | 1 | 102400 | 2048000 | 2048000 | 9 | 128 | 0 | 1499082 | 10 | 60.0 | 2.5617 | 0.5173 |
| concurrent | validation_failed | 10 | 10 | 1 | 102400 | 2048000 | 2048000 | 10 | 98 | 0 | 1191909 | 10 | 10.0 | 2.4976 | 0.5153 |
| multi-port | passed | 10 | 10 | 2 | 10240 | 204800 | 204800 | 10 | 100 | 0 | 204800 | 10 | 100.0 | 2.7832 | 0.5051 |
