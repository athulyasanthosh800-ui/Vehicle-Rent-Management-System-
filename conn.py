import mysql.connector

username = 'root'
password = ''
host = 'localhost'
database = 'vehicle'

try:
    connection = mysql.connector.connect(
        user=username,
        password=password,
        host=host,
        database=database
    )
    print("Connected to the database successfully!")
except mysql.connector.Error as err:
    print(f"Failed to connect to the database: {err}")
