# Loopback validation measurements

A dash indicates an unavailable measurement. Wall time includes setup and shutdown.

| scenario | status | planned connections | generated connections | server ports | bytes per direction | expected payload bytes | generated payload bytes | captured connections | captured packets | skipped packets | captured payload bytes | output files | payload validation percent | wall seconds | capture cpu seconds |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| single | traffic_only | 1 | 1 | 1 | 1024 | 2048 | 2048 | — | — | — | — | — | — | 0.054 | — |
| five | traffic_only | 5 | 5 | 1 | 10240 | 102400 | 102400 | — | — | — | — | — | — | 0.0546 | — |
| ten | traffic_only | 10 | 10 | 1 | 102400 | 2048000 | 2048000 | — | — | — | — | — | — | 4.9882 | — |
| concurrent | traffic_only | 10 | 10 | 1 | 102400 | 2048000 | 2048000 | — | — | — | — | — | — | 0.5113 | — |
| multi-port | traffic_only | 10 | 10 | 2 | 10240 | 204800 | 204800 | — | — | — | — | — | — | 0.1069 | — |
