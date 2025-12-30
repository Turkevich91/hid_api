import hid
import time
import sys

# ID устройства CP2112
VID = 0x10C4
PID = 0xEA90

# Адрес батареи (Smart Battery Data Specification)
# По стандарту 0x0B (в 7-битном виде).
# Некоторые библиотеки хотят 8-битный (0x16), но CP2112 обычно берет 7-битный.
BATTERY_ADDRESS = 0x0B


def get_device():
    try:
        h = hid.device()
        h.open(VID, PID)
        h.set_nonblocking(1)  # Не блокировать, если нет ответа
        return h
    except Exception as e:
        return None


def read_register(dev, reg):
    # Формируем пакет для CP2112
    # 0x10 = SMBus Read Request
    # Addr << 1 = сдвиг адреса для записи (бит R/W добавляет контроллер)
    # 0x02 = читать 2 байта (Word)
    # reg = номер регистра (0x09 для вольтажа)

    buf = [0x10, BATTERY_ADDRESS << 1, 0x02, reg]
    try:
        dev.write(buf)
        time.sleep(0.02)  # Даем время чипу ответить

        # Читаем ответ (64 байта - стандартный репорт USB HID)
        res = dev.read(64)

        # Проверяем:
        # res[0] == 0x13 (SMBus Read Response)
        # res[1] == 0x00 (Status: OK)
        # res[2] == 0x02 (Length: 2 bytes read)
        if res and res[0] == 0x13 and res[1] == 0x00 and res[2] == 0x02:
            # Данные приходят в Little Endian (младший байт первый)
            val = res[3] + (res[4] << 8)
            return val
    except Exception as e:
        return None
    return None


print(f"--- ЗАПУСК СКАНЕРА (CP2112) ---")
print(f"Ищу устройство VID={hex(VID)} PID={hex(PID)}...")

device = get_device()
if not device:
    print("ОШИБКА: Адаптер CP2112 не найден в USB!")
    sys.exit(1)

print("Адаптер найден. Начинаю сканирование шины...")
print("Тыкай проводами в разъем. Как будет контакт — появятся цифры.")

# Короткий спиннер для отображения активности без разрастания строки
spinner = [".", "..", "...", " ..", "  .", "   "]
spin_idx = 0

while True:
    # 1. Пытаемся прочитать Вольтаж (Reg 0x09)
    # Это самый безопасный и базовый регистр.
    volts = read_register(device, 0x09)

    if volts:
        # УРА! Контакт есть
        sys.stdout.write("\r" + " " * 40 + "\r")
        sys.stdout.flush()
        print(f"\n[!!! КОНТАКТ ЕСТЬ !!!]")
        print(f"Voltage: {volts / 1000.0:.2f} V")

        # Сразу пробуем прочитать % заряда (Reg 0x0D)
        soc = read_register(device, 0x0D)
        if soc is not None:
            print(f"Charge:  {soc}%")

        # И статус (Reg 0x16) - там сидят ошибки
        status = read_register(device, 0x16)
        if status is not None:
            print(f"Status:  {bin(status)} (Hex: {hex(status)})")

        print("-" * 30)
        time.sleep(0.01)  # Чуть замедляемся, чтобы успеть прочитать
    else:
        # Контакта нет — показываем активность в одной строке
        sys.stdout.write(f"\rНет контакта {spinner[spin_idx]}")
        sys.stdout.flush()
        spin_idx = (spin_idx + 1) % len(spinner)
        time.sleep(0.01)