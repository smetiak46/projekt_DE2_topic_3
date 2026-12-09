
import time
from machine import I2C, Pin, UART
from sh1106 import SH1106_I2C
from math import atan2, sin, cos, radians, degrees

# ==================================================
# I2C INITIALIZATION
# ==================================================

i2c = I2C(0, sda=Pin(4), scl=Pin(5), freq=100000)


# ==================================================
# MPU6050 GYROSCOPE
# ==================================================

MPU_add = 0x68
PWR_MGMT_1 = 0x6B
GYRO_XOUT0 = 0x43
GYRO_SCALE_MODIFIER_250DEG = 131.0


class MPU_gyro:

    def __init__(self):

        i2c.writeto_mem(MPU_add, PWR_MGMT_1, b'\x00')

        self.offset_x = 0
        self.offset_y = 0
        self.offset_z = 0

    def w_to_degree(self, high, low):

        value = (high << 8) | low

        if value > 32767:
            value -= 65536

        return value

    def gyro_read(self):

        data = i2c.readfrom_mem(MPU_add, GYRO_XOUT0, 6)

        x = self.w_to_degree(data[0], data[1])
        y = self.w_to_degree(data[2], data[3])
        z = self.w_to_degree(data[4], data[5])

        x_deg = x / GYRO_SCALE_MODIFIER_250DEG
        y_deg = y / GYRO_SCALE_MODIFIER_250DEG
        z_deg = z / GYRO_SCALE_MODIFIER_250DEG

        return x_deg, y_deg, z_deg

    def calibrate(self, samples=200):

        print("GYROSCOPE CALIBRATION")
        print("Keep sensor completely still!")

        offset_x = 0
        offset_y = 0
        offset_z = 0

        for i in range(samples):

            x, y, z = self.gyro_read()

            offset_x += x
            offset_y += y
            offset_z += z

            time.sleep_ms(5)

        self.offset_x = offset_x / samples
        self.offset_y = offset_y / samples
        self.offset_z = offset_z / samples

        print("CALIBRATION COMPLETE")

        print("X offset:", self.offset_x)
        print("Y offset:", self.offset_y)
        print("Z offset:", self.offset_z)


mpu_gyro = MPU_gyro()


# ==================================================
# MPU6050 ACCELEROMETER
# ==================================================

class MPU_ACC:

    def __init__(self):

        self.i2c = i2c
        self.MPU_ADDR = 0x68

    def read_raw_data(self, reg):

        data = self.i2c.readfrom_mem(self.MPU_ADDR, reg, 2)

        value = (data[0] << 8) | data[1]

        if value > 32767:
            value -= 65536

        return value

    def read_acc(self):

        acc_x = self.read_raw_data(0x3B)
        acc_y = self.read_raw_data(0x3D)
        acc_z = self.read_raw_data(0x3F)

        Ax = (acc_x / 16384.0) * 9.81
        Ay = (acc_y / 16384.0) * 9.81
        Az = (acc_z / 16384.0) * 9.81

        return Ax, Ay, Az


mpu_acc = MPU_ACC()


# ==================================================
# COMPASS
# ==================================================

class Compass:

    def __init__(self, reference_heading=0):

        self.heading = reference_heading
        self.previous_time = time.ticks_ms()

    def estimate_heading(self, gyro_z):

        current_time = time.ticks_ms()

        dt = time.ticks_diff(
            current_time, self.previous_time
        ) / 1000

        self.previous_time = current_time

        gyro_z -= mpu_gyro.offset_z

        self.heading -= gyro_z * dt

        self.heading %= 360

        return self.heading

    def get_direction(self):

        directions = [
            "N", "NE", "E", "SE",
            "S", "SW", "W", "NW"
        ]

        index = int((self.heading + 22.5) / 45) % 8

        return directions[index]


# ==================================================
# GPS MODULE
# ==================================================

class GPS:

    def __init__(self, TX, RX):

        self.gps = UART(
            0, baudrate=9600, tx=TX, rx=RX
        )

        self.gps_status = False
        self.latitude = 0
        self.longitude = 0

    def print_coords(self):

        data = self.gps.readline()

        if not data:
            return None

        try:

            data = data.decode("ascii", "ignore").strip()
            data_split = data.split(",")

            if data_split[0] not in ("$GPGGA", "$GNGGA"):
                return None

            if len(data_split) < 7:
                return None

            fix = data_split[6]

            if fix == "0":

                self.gps_status = False
                return None

            latitude = data_split[2]
            latitude_dir = data_split[3]

            longitude = data_split[4]
            longitude_dir = data_split[5]

            if not latitude or not longitude:

                self.gps_status = False
                return None

            latitude = self.convert_coords(
                latitude, latitude_dir
            )

            longitude = self.convert_coords(
                longitude, longitude_dir
            )

            self.gps_status = True

            self.latitude = latitude
            self.longitude = longitude

            return latitude, longitude, fix

        except (ValueError, IndexError):

            return None
    
    def get_average_position(self, readings=5):

        latitudes = []
        longitudes = []

        while len(latitudes) < readings:

            coords = self.print_coords()

            if coords:
                lat, lon, fix = coords

                latitudes.append(lat)
                longitudes.append(lon)

            time.sleep(0.1)

        return (
            sum(latitudes) / readings,
            sum(longitudes) / readings
        )

    def get_direction(self, wait_time=15):

        first = self.get_average_position()

        print("First position:", first)
        print("Move straight for direction calibration")

        time.sleep(wait_time)

        second = self.get_average_position()

        print("Second position:", second)

        lat1, lon1 = first
        lat2, lon2 = second

        lat1 = radians(lat1)
        lat2 = radians(lat2)
        lon1 = radians(lon1)
        lon2 = radians(lon2)

        delta_lon = lon2 - lon1

        x = sin(delta_lon) * cos(lat2)

        y = (
            cos(lat1) * sin(lat2)
            - sin(lat1) * cos(lat2) * cos(delta_lon)
        )

        bearing = degrees(atan2(x, y))

        return (bearing + 360) % 360

    def convert_coords(self, coordinate, direction):

        if direction in ("N", "S"):

            degrees_value = int(coordinate[:2])
            minutes = float(coordinate[2:])

        else:

            degrees_value = int(coordinate[:3])
            minutes = float(coordinate[3:])

        decimal = degrees_value + minutes / 60

        if direction in ("S", "W"):
            decimal *= -1

        return decimal


gps = GPS(TX=0, RX=1)


# ==================================================
# GPS DATA LOGGER - CSV FILE
# ==================================================

class GPSLogger:

    def __init__(self, filename="gps_log.csv"):

        self.filename = filename

        try:

            with open(self.filename, "x") as file:

                file.write(
                    "Time_ms,Latitude,Longitude,"
                    "Heading,Direction,Acc_X,Acc_Y,Acc_Z\n"
                )

        except OSError:
            pass

    def save_position(
        self, latitude, longitude,
        heading, direction, Ax, Ay, Az
    ):

        try:

            current_time = time.ticks_ms()

            with open(self.filename, "a") as file:

                file.write(
                    "{},{:.6f},{:.6f},{:.2f},{},{:.3f},{:.3f},{:.3f}\n".format(
                        current_time,
                        latitude,
                        longitude,
                        heading,
                        direction,
                        Ax, Ay, Az
                    )
                )

            print("GPS DATA SAVED")

        except OSError as e:

            print("FILE ERROR:", e)


gps_logger = GPSLogger()


# ==================================================
# PUSH BUTTON
# ==================================================

class PushButton:

    def __init__(self, pin):

        self.button = Pin(pin, Pin.IN, Pin.PULL_UP)
        self.last_state = 1

    def pressed(self):

        current_state = self.button.value()

        if self.last_state == 1 and current_state == 0:

            self.last_state = current_state
            time.sleep_ms(50)

            return True

        self.last_state = current_state

        return False


button = PushButton(15)


# ==================================================
# OLED
# ==================================================

class OLED:

    def __init__(self):

        self.i2c = i2c

        self.oled = SH1106_I2C(
            self.i2c, 128, 64, addr=0x3C
        )

    def gps_status_text(self, gps_status):

        if gps_status:
            return "GPS: ON"

        return "GPS: OFF"

    def show_gyro(self, x_deg, y_deg, z_deg, gps_status):

        self.oled.fill(0)

        self.oled.text("GYRO", 0, 0)
        self.oled.text(self.gps_status_text(gps_status), 75, 0)

        self.oled.text("X: {:.1f} deg/s".format(x_deg), 0, 20)
        self.oled.text("Y: {:.1f} deg/s".format(y_deg), 0, 35)
        self.oled.text("Z: {:.1f} deg/s".format(z_deg), 0, 50)

        self.oled.show()

    def show_acc(self, Ax, Ay, Az, gps_status):

        self.oled.fill(0)

        self.oled.text("ACC", 0, 0)
        self.oled.text(self.gps_status_text(gps_status), 75, 0)

        self.oled.text("X: {:.1f} m/s2".format(Ax), 0, 20)
        self.oled.text("Y: {:.1f} m/s2".format(Ay), 0, 35)
        self.oled.text("Z: {:.1f} m/s2".format(Az), 0, 50)

        self.oled.show()

    def show_gps(self, latitude, longitude, gps_status):

        self.oled.fill(0)

        self.oled.text("GPS", 0, 0)
        self.oled.text(self.gps_status_text(gps_status), 75, 0)

        self.oled.text("LAT:", 0, 20)
        self.oled.text("{:.5f}".format(latitude), 30, 20)

        self.oled.text("LON:", 0, 40)
        self.oled.text("{:.5f}".format(longitude), 30, 40)

        self.oled.show()

    def show_gps_no_fix(self):

        self.oled.fill(0)

        self.oled.text("GPS", 0, 0)
        self.oled.text("GPS: OFF", 75, 0)
        self.oled.text("NO GPS FIX", 0, 25)
        self.oled.text("Waiting for signal...", 0, 45)

        self.oled.show()

    def show_compass(self, heading, direction):

        self.oled.fill(0)

        self.oled.text("COMPASS", 0, 0)

        self.oled.text(
            "Heading: {:.1f}".format(heading),
            0, 20
        )

        self.oled.text(
            "Direction: " + direction,
            0, 40
        )

        self.oled.show()

    def show_calibration(self):

        self.oled.fill(0)

        self.oled.text("Calibrating", 0, 0)
        self.oled.text("Keep sensor still", 0, 20)

        self.oled.show()


oled = OLED()


# ==================================================
# CALIBRATION AND INITIALIZATION
# ==================================================

oled.show_calibration()

time.sleep(2)

mpu_gyro.calibrate(samples=200)

# Determine initial GPS bearing

print("GPS DIRECTION CALIBRATION")
print("Wait for GPS positions...")

gps_heading = None

while gps_heading is None:

    try:
        # Wait for GPS movement to determine direction
        gps_heading = None
        print("GPS direction requires two valid positions.")
        gps_heading = gps.get_direction()
    except Exception as e:
        print("GPS ERROR:", e)

# Initialize compass
compass = Compass(gps_heading)

screen = 0


# ==================================================
# MAIN PROGRAM
# ==================================================

while True:

    # PUSH BUTTON

    if button.pressed():

        screen += 1

        if screen > 3:
            screen = 0

    # GYROSCOPE

    x_deg, y_deg, z_deg = mpu_gyro.gyro_read()

    heading = compass.estimate_heading(z_deg)

    direction = compass.get_direction()

    # ACCELEROMETER

    Ax, Ay, Az = mpu_acc.read_acc()

    # GPS

    coords = gps.print_coords()

    if coords is not None:

        latitude, longitude, fix = coords

        print("Latitude:", latitude)
        print("Longitude:", longitude)

        # SAVE ALL DATA TO CSV

        gps_logger.save_position(
            latitude,
            longitude,
            heading,
            direction,
            Ax, Ay, Az
        )

    else:

        print("GPS: NO FIX")

    print("----------------------")

    # OLED UPDATE

    if screen == 0:

        oled.show_gyro(
            x_deg, y_deg, z_deg, gps.gps_status
        )

    elif screen == 1:

        oled.show_acc(
            Ax, Ay, Az, gps.gps_status
        )

    elif screen == 2:

        if gps.gps_status:

            oled.show_gps(
                gps.latitude,
                gps.longitude,
                gps.gps_status
            )

        else:

            oled.show_gps_no_fix()

    elif screen == 3:

        oled.show_compass(
            heading, direction
        )

    time.sleep(0.1)
