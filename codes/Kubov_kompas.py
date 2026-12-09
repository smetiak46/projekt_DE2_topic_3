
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

    # GYROSCOPE CALIBRATION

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
# COMPASS / CARDINAL DIRECTION ESTIMATION
# ==================================================

class Compass:

    def __init__(self, reference_heading=0):

        # Initial reference heading
        self.heading = reference_heading

        self.previous_time = time.ticks_ms()

    def estimate_heading(self, gyro_z):

        current_time = time.ticks_ms()

        dt = time.ticks_diff(
            current_time, self.previous_time
        ) / 1000

        self.previous_time = current_time

        # Remove gyroscope bias
        gyro_z -= mpu_gyro.offset_z

        # Integrate angular velocity
        self.heading += gyro_z * dt

        # Normalize heading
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

        self.gps = UART(0, baudrate=9600, tx=TX, rx=RX)

        self.gps_status = False
        self.latitude = 0
        self.longitude = 0

    def print_data(self):

        data = self.gps.readline()

        if data:
            print(data.strip())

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

    def convert_coords(self, coordinate, direction):

        if direction in ("N", "S"):

            degrees = int(coordinate[:2])
            minutes = float(coordinate[2:])

        else:

            degrees = int(coordinate[:3])
            minutes = float(coordinate[3:])

        decimal = degrees + minutes / 60

        if direction in ("S", "W"):
            decimal *= -1

        return decimal

    def get_average_position(self, readings=5):
        latitudes = []
        longitudes = []

        while len(latitudes) < readings:
            coords = self.print_coords()

            if coords:
                latitude, longitude, fix = coords

                latitudes.append(latitude)
                longitudes.append(longitude)

            time.sleep(0.1)

        avg_latitude = sum(latitudes) / readings
        avg_longitude = sum(longitudes) / readings

        return avg_latitude, avg_longitude
    
    def get_direction(self, wait_time=15):
        first = None

        while first is None:
            first = self.get_average_position()
            time.sleep(0.1)

        print("First position:", first)

        time.sleep(wait_time)

        second = None

        while second is None:
            second = self.get_average_position()
            time.sleep(0.1)

        print("Second position:", second)

        lat1, lon1 = first
        lat2, lon2 = second

        lat1 = radians(lat1)
        lat2 = radians(lat2)
        lon1 = radians(lon1)
        lon2 = radians(lon2)

        delta_lon = lon2 - lon1

        x = sin(delta_lon) * cos(lat2)

        y = cos(lat1) * sin(lat2) - sin(lat1) * cos(lat2) * cos(delta_lon)

        bearing = degrees(atan2(x, y))

        bearing = (bearing + 360) % 360

        return bearing


gps = GPS(TX=0, RX=1)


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

    # GYROSCOPE SCREEN

    def show_gyro(self, x_deg, y_deg, z_deg, gps_status):

        self.oled.fill(0)

        self.oled.text("GYRO", 0, 0)
        self.oled.text(self.gps_status_text(gps_status), 75, 0)

        self.oled.text("X: {:.1f} deg/s".format(x_deg), 0, 20)
        self.oled.text("Y: {:.1f} deg/s".format(y_deg), 0, 35)
        self.oled.text("Z: {:.1f} deg/s".format(z_deg), 0, 50)

        self.oled.show()

    # ACCELEROMETER SCREEN

    def show_acc(self, Ax, Ay, Az, gps_status):

        self.oled.fill(0)

        self.oled.text("ACC", 0, 0)
        self.oled.text(self.gps_status_text(gps_status), 75, 0)

        self.oled.text("X: {:.1f} m/s2".format(Ax), 0, 20)
        self.oled.text("Y: {:.1f} m/s2".format(Ay), 0, 35)
        self.oled.text("Z: {:.1f} m/s2".format(Az), 0, 50)

        self.oled.show()

    # GPS SCREEN

    def show_gps(self, latitude, longitude, gps_status):

        self.oled.fill(0)

        self.oled.text("GPS", 0, 0)
        self.oled.text(self.gps_status_text(gps_status), 75, 0)

        self.oled.text("LAT:", 0, 20)
        self.oled.text("{:.5f}".format(latitude), 30, 20)

        self.oled.text("LON:", 0, 40)
        self.oled.text("{:.5f}".format(longitude), 30, 40)

        self.oled.show()

    # GPS NO FIX SCREEN

    def show_gps_no_fix(self):

        self.oled.fill(0)

        self.oled.text("GPS", 0, 0)
        self.oled.text("GPS: OFF", 75, 0)
        self.oled.text("NO GPS FIX", 0, 25)
        self.oled.text("Waiting for signal...", 0, 45)

        self.oled.show()

    # COMPASS SCREEN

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

        self.oled.text("Walk straight", 0, 20)


oled = OLED()


# ==================================================
# DISPLAY SCREEN
# ==================================================

# 0 = Gyroscope
# 1 = Accelerometer
# 2 = GPS
# 3 = Compass
# 4 = calibration

screen = 4

# ==================================================
# CALIBRATION AND INITIALIZATION
# ==================================================

time.sleep(2)

mpu_gyro.calibrate(samples=200)

# SET REFERENCE DIRECTION
# 0 = North (known starting direction)
# 90 = East
# 180 = South
# 270 = West

compass = Compass(gps.get_direction())

screen = 0

# ==================================================
# MAIN PROGRAM
# ==================================================

while True:

    # CHECK PUSH BUTTON

    if button.pressed():

        screen += 1

        if screen > 3:
            screen = 0

    # READ GYROSCOPE

    x_deg, y_deg, z_deg = mpu_gyro.gyro_read()

    print("GYROSCOPE")

    print("X:", x_deg, "deg/s")
    print("Y:", y_deg, "deg/s")
    print("Z:", z_deg, "deg/s")

    # ESTIMATE COMPASS HEADING

    print("Go in a straight line")
    
    heading = compass.estimate_heading(z_deg)

    direction = compass.get_direction()

    print("COMPASS")

    print("Heading:", heading, "degrees")
    print("Direction:", direction)

    # READ ACCELEROMETER

    Ax, Ay, Az = mpu_acc.read_acc()

    print("ACCELEROMETER")

    print("X:", Ax, "m/s^2")
    print("Y:", Ay, "m/s^2")
    print("Z:", Az, "m/s^2")

    # READ GPS

    coords = gps.print_coords()

    if coords is not None:

        latitude, longitude, fix = coords

        print("Latitude:", latitude, "Longitude:", longitude)

    else:

        print("GPS: NO FIX")

    print("----------------------")

    # UPDATE OLED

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

    elif screen == 4:
        oled.show_calibration()

    time.sleep(0.1)
