import hid
import time
import struct

# CP2112 IDs
VID = 0x10C4
PID = 0xEA90


class CP2112:
    def __init__(self, vid, pid):
        self.device = hid.device()
        self.device.open(vid, pid)
        self.device.set_nonblocking(0)
        print(f"Connected to CP2112: {self.device.get_manufacturer_string()} {self.device.get_product_string()}")
        self.configure_smbus()

    def configure_smbus(self):
        # Config SMBus timing (Report ID 0x14)
        # Настраиваем скорость 100khz, таймауты и т.д.
        # Структура: [ID, ClockDivider(MSB), ClockDivider(LSB), DeviceAddress, AutoSendRead, WriteTimeout(MSB)...]
        # Для 100kHz divider примерно 0x00, 0x01 (зависит от версии чипа, ставим авто)

        # Reset and config GPIO (Report 0x04) - включаем TX/RX
        # Просто сбросим конфигурацию в дефолт
        pass  # Обычно дефолт работает, если нет - добавим инициализацию

    def smbus_read_word(self, slave_addr, command):
        # 1. Отправляем запрос на чтение (SMBus Read Word Request)
        # Report ID 0x10 (Data Read Request)
        # Slave Addr (shifted), Length, Command

        slave_addr_8bit = slave_addr << 1

        # Report ID 0x10: [0x10, SlaveAddr, Length, Command]
        # Читаем 2 байта (Word)
        buffer = [0x10, slave_addr_8bit, 0x02, command]
        self.device.write(buffer)

        # 2. Ждем и читаем ответ
        # CP2112 возвращает Report ID 0x13 (Read Response)
        # Структура: [0x13, Status, Length, Data0, Data1...]

        time.sleep(0.05)  # Небольшая задержка для обработки
        response = self.device.read(64)

        if not response:
            print("No response from CP2112")
            return None

        if response[0] != 0x13:
            print(f"Unexpected report ID: {hex(response[0])}")
            return None

        status = response[1]
        if status == 0x00:  # Success
            # Данные приходят в Little Endian
            val = response[3] + (response[4] << 8)
            return val
        elif status == 0x01:
            print("Timeout / Device not found (Address NACK)")
        elif status == 0x02:
            print("Busy / Arbitration Lost")
        else:
            print(f"Unknown Status: {hex(status)}")
        return None

    def close(self):
        self.device.close()


# --- MAIN ---
try:
    adapter = CP2112(VID, PID)

    # Стандартный адрес батареи (Smart Battery) = 0x0B (7-bit)
    BATTERY_ADDRESS = 0x0B

    print("\n--- Reading Smart Battery Data ---")

    # 0x09 = Voltage (mV)
    voltage = adapter.smbus_read_word(BATTERY_ADDRESS, 0x09)
    if voltage is not None:
        print(f"Voltage: {voltage / 1000.0} V")
    else:
        print("Failed to read Voltage. Check wiring!")

    # 0x0D = Relative State of Charge (%)
    soc = adapter.smbus_read_word(BATTERY_ADDRESS, 0x0D)
    if soc is not None:
        print(f"Charge:  {soc} %")

    # 0x17 = Cycle Count
    cycles = adapter.smbus_read_word(BATTERY_ADDRESS, 0x17)
    if cycles is not None:
        print(f"Cycles:  {cycles}")

    # 0x01 = Battery Status (Флаги ошибок!)
    status = adapter.smbus_read_word(BATTERY_ADDRESS, 0x16)
    if status is not None:
        print(f"Status Register: {bin(status)}")

    adapter.close()

except IOError as e:
    print(f"Ошибка: Не найдено устройство CP2112. {e}")
except Exception as e:
    print(f"Ошибка: {e}")