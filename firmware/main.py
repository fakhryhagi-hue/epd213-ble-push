import time
# 800ms safety window so USB REPL Ctrl-C always works cleanly
time.sleep_ms(800)
import epd_ble_server
epd_ble_server.run()
