import cgi
import mysql.connector

# Establish database connection
conn = mysql.connector.connect(
    host="localhost",
    user="root",
    password="",
    database="vehicle"
)

# Create a cursor object
cursor = conn.cursor()

# Get the verification code from the HTML form
form = cgi.FieldStorage()
verification_code = form.getvalue('verification_code')

# Check the verification code against the code stored in the database
sql = "SELECT * FROM polls_booking WHERE verification_code = %s"
cursor.execute(sql, (verification_code,))
result = cursor.fetchone()

if result:
    # Verification code is correct, update the database to reflect this
    sql = "UPDATE polls_booking SET is_verified = 1 WHERE verification_code = %s"
    cursor.execute(sql, (verification_code,))
    conn.commit()

    print("Content-type: text/html\n")
    print("<html><body>")
    print("<h2>Email address verified successfully!</h2>")
    print("</body></html>")
else:
    print("Content-type: text/html\n")
    print("<html><body>")
    print("<h2>Invalid verification code.</h2>")
    print("</body></html>")

# Close the cursor and connection
cursor.close()
conn.close()

