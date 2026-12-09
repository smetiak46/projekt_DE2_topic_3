from machine import Pin, UART
from time import sleep
from math import atan2, sin, cos, radians, degrees

class GPS():
    def __init__(self, TX, RX):
        self.gps = UART(0, baudrate = 9600, tx = TX, rx = RX)
    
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

            # Check GPS fix
            if data_split[6] == "0":
                return None

            latitude = data_split[2]
            latitude_dir = data_split[3]
            longitude = data_split[4]
            longitude_dir = data_split[5]

            if not latitude or not longitude:
                return None

            latitude = self.convert_coords(latitude, latitude_dir)
            longitude = self.convert_coords(longitude, longitude_dir)

            return latitude, longitude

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
                latitude, longitude = coords

                latitudes.append(latitude)
                longitudes.append(longitude)

            sleep(0.1)

        avg_latitude = sum(latitudes) / readings
        avg_longitude = sum(longitudes) / readings

        return avg_latitude, avg_longitude
    
    def get_direction(self, wait_time=15):
        first = None

        while first is None:
            first = self.get_average_position()
            sleep(0.1)

        print("First position:", first)

        sleep(wait_time)

        second = None

        while second is None:
            second = self.get_average_position()
            sleep(0.1)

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
    
if __name__ == "__main__":
    gps = GPS(0, 1)
    print("test")
    
    try:
        while True:
            coords = gps.print_coords()

            if coords:
                latitude, longitude = coords

                print("Latitude:", latitude , "Longitude:", longitude)

            sleep(0.1)
            print(gps.get_direction(),"°")
    except KeyboardInterrupt:
        print("Code stopped")
