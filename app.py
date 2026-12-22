import mysql.connector

# Connect to the database
db = mysql.connector.connect(
    host="localhost",
    user="root",
    password="",
    database="vehicle"
)

def con_view(request):
    if request.method == 'POST':
        empid = request.POST.get('empid')
        empname = request.POST.get('empname')
        address = request.POST.get('address')
        licence_no = request.POST.get('licence_no')
        license_img = request.FILES.get('license_img')
        password = request.POST.get('password')
        role = request.POST.get('role')

        # Create a cursor object
        cursor = db.cursor()

        # Convert the image file to bytes
        license_img_bytes = license_img.read()

        # Insert data into the employe table
        insert_query = """
            INSERT INTO employe (
                emp_id,
                emp_name,
                address,
                licence_no,
                licence_img,
                password,
                role
            ) VALUES (
                %s,
                %s,
                %s,
                %s,
                %s,
                %s,
                %s
            )
        """
        cursor.execute(insert_query, (
            empid,
            empname,
            address,
            licence_no,
            license_img_bytes,
            password,
            role
        ))

        # Commit the changes
        db.commit()

        # Close the cursor and database connection
        cursor.close()
        db.close()

        return HttpResponse("Employee added successfully!")
    return HttpResponse("This view handles POST requests only.")

