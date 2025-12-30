import hid
import time
import sys

# CP2112 IDs
VID = 0x10C4
PID = 0xEA90
BATTERY_ADDRESS = 0x0B


def get_device():
    try:
        h = hid.device()
        h.open(VID, PID)
        h.set_nonblocking(1)
        return h
    except:
        return None


dev = get_device()
if not dev:
    print("CP2112 не найден!")
    sys.exit()

print(">>> ТУРБО-РЕЖИМ АКТИВИРОВАН <<<")
print("Жду пробуждения BMS... (Долблю запросами)")

# Буфер команды чтения вольтажа (заранее подготовлен)
# 0x10 = Read Request, Addr<<1, Len=2, Reg=0x09 (Voltage)
req_buf = [0x10, BATTERY_ADDRESS << 1, 0x02, 0x09]

while True:
    try:
        # 1. Отправляем запрос без задержек
        dev.write(req_buf)

        # 2. Пытаемся читать ответ
        # Читаем сразу, USB HID буферизирует ответы
        res = dev.read(64)

        # Если ответ есть и он корректный (0x13 = Read Response)
        if res and res[0] == 0x13 and res[1] == 0x00:
            volts = res[3] + (res[4] << 8)
            print(f"\n[ПОЙМАЛ!] Voltage: {volts / 1000.0:.2f} V")

            # Раз уж поймали, пробуем вытянуть статус ошибки
            # Отправляем запрос на Reg 0x16 (BatteryStatus)
            dev.write([0x10, BATTERY_ADDRESS << 1, 0x02, 0x16])
            time.sleep(0.01)  # Тут микро-пауза нужна
            res_st = dev.read(64)
            if res_st and res_st[0] == 0x13:
                status = res_st[3] + (res_st[4] << 8)
                print(f"STATUS: {bin(status)} (Hex: {hex(status)})")
                break  # Выходим, чтобы ты успел прочитать

    except Exception:
        pass

    # Никаких time.sleep()!