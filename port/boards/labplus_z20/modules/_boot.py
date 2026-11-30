import time
import gc
import uos
import ubinascii
import machine
import os
from flashbdev import bdev
from machine import Pin

Pin(21, Pin.OUT, value=0)

print("boot...")

try:
    if bdev:
        uos.mount(bdev, "/")
except OSError:
    import inisetup
    vfs = inisetup.setup()
    
# 硬件复位标志
for count in range(3):
    print("=$%#=")
    time.sleep_ms(50)


# 板子型号判断  
try:
    print("labplus_z20")
except:
    print("Unknown machine")
    

# mac地址
try:
    mac = '$#mac:{}#$'.format(ubinascii.hexlify(machine.unique_id()).decode().upper())
    print(mac)
except:
    print('$#mac:{}#$'.format('Unknown mac'))
    
# import lcd
# lcd.draw_logo()

gc.collect()
