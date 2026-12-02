from flask import Flask, render_template, request, redirect, url_for, flash,session
from flask_mysqldb import MySQL
import os
from werkzeug.utils import secure_filename
from flask import Flask, render_template, request, redirect, url_for, flash,session
from flask_mysqldb import MySQL
import os
from werkzeug.utils import secure_filename
from flask_mail import Mail, Message
import smtplib
from email.mime.text import MIMEText
import os
from werkzeug.utils import secure_filename
import os
import time
from werkzeug.utils import secure_filename
import datetime
from flask import flash, redirect, url_for
app = Flask(__name__)



# 🔥 MAIL CONFIG
app.config['MAIL_SERVER'] = 'smtp.gmail.com'
app.config['MAIL_PORT'] = 587
app.config['MAIL_USE_TLS'] = True
app.config['MAIL_USE_SSL'] = False
app.config['MAIL_USERNAME'] = 'careconnect2407@gmail.com'   # உங்கள் Gmail
app.config['MAIL_PASSWORD'] = 'yxuzitewacxszbhh'

mail = Mail(app)


app.secret_key = "supersecretkey"
UPLOAD_FOLDER = 'static/uploads'
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
# MySQL Configuration
app.config['MYSQL_HOST'] = 'localhost'
app.config['MYSQL_USER'] = 'root'
app.config['MYSQL_PASSWORD'] = 'Paramesh@1234'   # <-- change this
app.config['MYSQL_DB'] = 'careconnect1'
# ---------------- MAIL CONFIG ----------------
mysql = MySQL(app)


# ---------------- HOME ----------------
@app.route('/')
def home():
    return render_template('index.html')


# ---------------- REGISTER ----------------
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        fullname = request.form['fullname']
        email = request.form['email']
        password = request.form['password']
        role = request.form['role']

        cur = mysql.connection.cursor()
        cur.execute("INSERT INTO users(fullname,email,password,role) VALUES(%s,%s,%s,%s)",
                    (fullname, email, password, role))
        mysql.connection.commit()
        cur.close()

        flash("Registration Successful! Please Login.")
        return redirect(url_for('login'))

    return render_template('register.html')


# ---------------- LOGIN ----------------
from flask import session, flash

@app.route('/login', methods=['GET','POST'])
def login():
    if request.method == "POST":

        email = request.form['email']
        password = request.form['password']

        # ✅ Correct cursor method
        cur = mysql.connection.cursor()

        cur.execute("SELECT * FROM users WHERE email=%s AND password=%s", (email, password))
        user = cur.fetchone()

        cur.close()

        if user:
            session['user_id'] = user[0]
            session['name'] = user[1]
            session['role'] = user[4].strip().lower()

            if session['role'] == 'donor':
                return redirect('/donor')

            elif session['role'] == 'volunteer':
                return redirect('/volunteer')

            elif session['role'] == 'admin':
                return redirect('/admin')
            elif session['role'] == 'orphanage':
                return redirect('/orphanage')

        else:
            flash("Invalid Email or Password ❌")

    return render_template("login.html")
# ---------------- FORGOT PASSWORD ----------------
@app.route('/forgot', methods=['GET', 'POST'])
def forgot():
    if request.method == 'POST':
        email = request.form['email']
        new_password = request.form['new_password']

        cur = mysql.connection.cursor()

        # Check if email exists
        cur.execute("SELECT * FROM users WHERE email=%s", (email,))
        user = cur.fetchone()

        if user:
            cur.execute("UPDATE users SET password=%s WHERE email=%s",
                        (new_password, email))
            mysql.connection.commit()
            flash("Password Updated Successfully ✅")
            return redirect(url_for('login'))
        else:
            flash("Email not registered ❌")

    return render_template("forgot.html")

@app.route('/admin')
def admin_page():
    if session.get('role') != 'admin':
        return "Unauthorized"

    cur = mysql.connection.cursor()
    cur.execute("SELECT * FROM needs WHERE status='Pending'")
    needs = cur.fetchall()
    cur.close()

    return render_template("admin.html", needs=needs)

@app.route('/approve/<int:id>')
def approve_need(id):
    if session.get('role') != 'admin':
        return "Unauthorized"

    cur = mysql.connection.cursor()
    cur.execute("UPDATE needs SET status='Approved' WHERE id=%s", (id,))
    mysql.connection.commit()
    cur.close()

    return redirect(url_for('admin_page'))


@app.route('/reject/<int:id>')
def reject_need(id):
    if session.get('role') != 'admin':
        return "Unauthorized"

    cur = mysql.connection.cursor()
    cur.execute("UPDATE needs SET status='Rejected' WHERE id=%s", (id,))
    mysql.connection.commit()
    cur.close()

    return redirect(url_for('admin_page'))




@app.route('/volunteer')
def volunteer_page():
    if session.get('role') == 'volunteer':
        return render_template("volunteerdashboard.html", name=session.get('name'))
    return "Unauthorized"


@app.route('/orphanage')
def orphanage_page():

    if session.get('role') != 'orphanage':
        return "Unauthorized"

    cur = mysql.connection.cursor()
    cur.execute("""
        SELECT orphanage_name, status, reject_msg
        FROM orphanage_verification
        WHERE user_id=%s
    """, (session['user_id'],))

    verification = cur.fetchone()
    cur.close()

    # Form submit pannala
    if verification is None:
        return redirect('/orphanage_profile')

    status = verification[1]

    # Pending → under verification page
    if status == "pending":
        return render_template("under_verification.html")

    # Rejected → show reason
    elif status == "rejected":
        return render_template(
            "orphanage_dashboard.html",
            orphanage_name=verification[0],
            reject_msg=verification[2]
        )

    # Approved → open dashboard
    elif status == "approved":

        cur = mysql.connection.cursor()
        cur.execute(
            "SELECT * FROM needs WHERE created_by=%s",
            (session.get('name'),)
        )
        needs = cur.fetchall()
        cur.close()

        return render_template(
            "orphanage.html",
            name=session.get('name'),
            needs=needs
        )
    return redirect('/orphanage_profile')
@app.route('/logout')
def logout():
    session.clear()
    return redirect('/login')   
# ---------------- CREATE NEED ----------------
  

# ---------------- VIEW NEEDS ----------------
@app.route('/create_need', methods=['GET', 'POST'])
def create_need_upload():

    if session.get('role') != 'orphanage':
        return "Unauthorized"

    if request.method == 'POST':

        title = request.form['title']
        category = request.form['category']
        quantity = request.form['quantity']
        description = request.form['description']
        orphanage_name = request.form['orphanage_name']
        location = request.form['location']

        import time

        image = request.files.get('image')

        filename = None  

        if image and image.filename != "":
            filename = str(int(time.time())) + "_" + secure_filename(image.filename)
            image.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))  

        cur = mysql.connection.cursor()

        cur.execute("""
            INSERT INTO needs
            (title, category, quantity, description, image, status, created_by, orphanage_name, location)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        """, (
            title,
            category,
            quantity,
            description,
            filename,
            'Pending',
            session.get('name'),
            orphanage_name,
            location
        ))

        mysql.connection.commit()
        cur.close()

        return redirect(url_for('orphanage_page'))

    return render_template("create_need.html")
@app.route('/delete_need/<int:id>')
def delete_need(id):
    if session.get('role') != 'orphanage':
        return "Unauthorized"

    cur = mysql.connection.cursor()
    cur.execute("DELETE FROM needs WHERE id=%s AND created_by=%s",
                (id, session.get('name')))
    mysql.connection.commit()
    cur.close()

    return redirect(url_for('orphanage_page'))

@app.route('/pending_needs')
def pending_needs():
    if session.get('role') != 'admin':
        return "Unauthorized"

    cur = mysql.connection.cursor()
    cur.execute("SELECT * FROM needs WHERE status='Pending'")
    needs = cur.fetchall()
    cur.close()

    return render_template("pending_needs.html", needs=needs)

@app.route('/view_needs')
def view_needs():

    if session.get('role') != 'donor':
        return "Unauthorized"

    cur = mysql.connection.cursor()
    cur.execute("SELECT * FROM needs WHERE status='Approved'")
    needs = cur.fetchall()
    cur.close()

    return render_template("view_needs.html", needs=needs)
@app.route('/my_donations')
def my_donations():
    donor_id = session.get('user_id')

    if not donor_id:
        return "Please login first"

    cur = mysql.connection.cursor()

    cur.execute("""
        SELECT n.title, n.category, d.quantity, d.donation_date, d.payment, d.status, d.category
        FROM donations d
        LEFT JOIN needs n ON d.need_id = n.id
        WHERE d.donor_id = %s AND d.status = 'Approved'
        ORDER BY d.donation_date DESC
    """, (donor_id,))

    donations = cur.fetchall()
    cur.close()

    return render_template("my_donations.html", donations=donations)
@app.route('/profile')
def profile():

    if session.get('role') != 'donor':
        return "Unauthorized"

    user_id = session.get('user_id')

    cur = mysql.connection.cursor()

    # Get user details
    cur.execute("SELECT fullname, email FROM users WHERE id=%s", (user_id,))
    user = cur.fetchone()

    # Count donations
    cur.execute("SELECT COUNT(*) FROM donations WHERE donor_id=%s", (user_id,))
    total_donations = cur.fetchone()[0]

    cur.close()

    return render_template("profile.html",
                           user=user,
                           total_donations=total_donations)


@app.route('/upload_photo', methods=['POST'])
def upload_photo():
    if 'profile_pic' not in request.files:
        return redirect('/profile')

    file = request.files['profile_pic']

    if file.filename == '':
        return redirect('/profile')

    filename = secure_filename(file.filename)
    file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))

    user_id = session['user_id']

    cur = mysql.connection.cursor()
    cur.execute("UPDATE users SET profile_pic=%s WHERE id=%s", (filename, user_id))
    mysql.connection.commit()

    return redirect('/profile')

@app.route("/edit_profile", methods=["POST"])
def edit_profile():

    if session.get('role') != 'donor':
        return "Unauthorized"

    user_id = session.get('user_id')

    new_name = request.form["name"]
    new_email = request.form["email"]

    cur = mysql.connection.cursor()

    cur.execute("""
        UPDATE users 
        SET fullname=%s, email=%s 
        WHERE id=%s
    """, (new_name, new_email, user_id))

    mysql.connection.commit()
    cur.close()

    flash("Profile Updated Successfully ✅")

    return redirect("/profile")


import qrcode
from flask import Flask, render_template, request, session, redirect, url_for

@app.route('/donate/<int:need_id>', methods=['GET', 'POST'])
def donate(need_id):

    if session.get('role') != 'donor':
        return "Unauthorized"

    # Fixed prices (lowercase only)
    fixed_prices = {
        "food": 100,
        "clothes": 500,
        "stationary": 200,
        "shoes": 500,
        "books": 300
    }

    cur = mysql.connection.cursor()
    cur.execute("SELECT * FROM needs WHERE id=%s", (need_id,))
    need = cur.fetchone()
    cur.close()

    if not need:
        return "Need not found"

    if request.method == 'POST':

        quantity = int(request.form['quantity'])
        available_qty = int(need[3])

        if quantity > available_qty:
            return "Quantity exceeds available stock"

        # Safe category match
        category = need[2].strip().lower()

        if category not in fixed_prices:
            return "Category price not configured"

        price_per_item = fixed_prices[category]
        total_amount = price_per_item * quantity

        print("TOTAL AMOUNT:", total_amount)

        # Save session
        session['donate_qty'] = quantity
        session['category'] = category
        session['need_id'] = need_id
        session['total_amount'] = total_amount

        # UPI details (NO spaces, NO special chars)
        upi_id = "muthumanohar0-2@oksbi"
        upi_name = "CareConnectDonation"

        # IMPORTANT: add .00
        upi_link = f"upi://pay?pa={upi_id}&pn={upi_name}&am={total_amount}.00&cu=INR"

        print("UPI LINK:", upi_link)

        # Generate QR
        qr_filename = f"static/uploads/upi_{session.get('user_id')}_{need_id}.png"
        img = qrcode.make(upi_link)
        img.save(qr_filename)

        session['qr_file'] = qr_filename

        return redirect(url_for('payment'))

    return render_template('donate.html', need=need)
@app.route('/all_posts')
def all_posts():
    if session.get('role') != 'admin':
        return "Unauthorized"

    cur = mysql.connection.cursor()
    # Fetch all posts/needs
    cur.execute("SELECT * FROM needs ORDER BY id DESC")
    posts = cur.fetchall()
    cur.close()

    return render_template("all_posts.html", posts=posts)
@app.route('/orphanage_profile', methods=['GET', 'POST'])
def orphanage_profile():
    if request.method == "POST":

        name = request.form.get('orphanage_name')
        phone = request.form.get('phone')
        address = request.form.get('address')
        orphanage_email = request.form.get('email')

        registration_number = request.form.get('registration_number')
        year = request.form.get('year')
        children = request.form.get('children_count')
        contact_person = request.form.get('contact_person')

        certificate = request.files.get('certificate')
        building_photo = request.files.get('building_photo')

        certificate_name = None
        building_name = None

        if certificate and certificate.filename != "":
            certificate_name = secure_filename(certificate.filename)
            certificate.save(os.path.join(app.config['UPLOAD_FOLDER'], certificate_name))

        if building_photo and building_photo.filename != "":
            building_name = secure_filename(building_photo.filename)
            building_photo.save(os.path.join(app.config['UPLOAD_FOLDER'], building_name))

        cur = mysql.connection.cursor()

        cur.execute("""
        INSERT INTO orphanage_verification
        (user_id, orphanage_name, registration_number, year_established, children_count, address, contact_person, phone, certificate, building_photo, status, email)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
        """, (
            session['user_id'],
            name,
            registration_number,
            year,
            children,
            address,
            contact_person,
            phone,
            certificate_name,
            building_name,
            'pending',
            orphanage_email
        ))

        mysql.connection.commit()
        cur.close()

        # ------------------ SEND MAIL TO ADMIN ------------------
        send_mail(
            "careconnect2407@gmail.com",
            "New Orphanage Registration Pending Approval",
            f"""
Hello Admin,

A new orphanage '{name}' has registered.

Details:
- Name: {name}
- Phone: {phone}
- Address: {address}
- Email: {orphanage_email}

Please review and approve on CareConnect.
"""
        )

        return render_template("sucess.html")

    return render_template("orphanage_profile.html")
@app.route('/admin_verification')
def admin_verification():

    if session.get('role') != 'admin':
        return "Unauthorized"

    cur = mysql.connection.cursor()
    cur.execute("SELECT * FROM orphanage_verification WHERE status='pending'")
    data = cur.fetchall()
    cur.close()

    return render_template("orphanage_verification.html", requests=data)
@app.route('/approve_orphanage/<int:id>')
def approve_orphanage(id):
    cur = mysql.connection.cursor()
    
    # Get orphanage name and email
    cur.execute("SELECT orphanage_name, email FROM orphanage_verification WHERE id=%s", (id,))
    orphanage = cur.fetchone()
    
    # Update status to approved
    cur.execute("UPDATE orphanage_verification SET status='approved' WHERE id=%s", (id,))
    mysql.connection.commit()
    cur.close()
    
    # Send approval email
    if orphanage:
        orphanage_name, orphanage_email = orphanage
        send_mail(
            orphanage_email,
            "CareConnect: Orphanage Approved ✅",
            f"""
Hello {orphanage_name},

Your orphanage registration has been approved by the admin.

You can now login to your CareConnect dashboard and start creating needs.

Thank you for joining CareConnect.
"""
        )
    
    return redirect('/admin_verification')
@app.route('/reject_orphanage/<int:orphanage_id>', methods=['POST'])
def reject_orphanage(orphanage_id):
    reject_msg = request.form.get('reject_msg')

    cur = mysql.connection.cursor()
    
    # Get orphanage name and email
    cur.execute("SELECT orphanage_name, email FROM orphanage_verification WHERE id=%s", (orphanage_id,))
    orphanage = cur.fetchone()
    
    # Update status and save rejection reason
    cur.execute("""
        UPDATE orphanage_verification
        SET status=%s, reject_msg=%s
        WHERE id=%s
    """, ('rejected', reject_msg, orphanage_id))

    mysql.connection.commit()
    cur.close()
    
    # Send rejection email
    if orphanage:
        orphanage_name, orphanage_email = orphanage
        send_mail(
            orphanage_email,
            "CareConnect: Orphanage Registration Rejected ❌",
            f"""
Hello {orphanage_name},

We are sorry to inform you that your orphanage registration has been rejected by the admin.

Reason: {reject_msg}

You can contact support for more details.

Thank you.
"""
        )

    return redirect(url_for('admin_verification'))
@app.route('/orphanage_dashboard')
def orphanage_dashboard():

    user_id = session.get('user_id')

    cur = mysql.connection.cursor()
    cur.execute("""
        SELECT orphanage_name, status, reject_msg
        FROM orphanage_verification
        WHERE user_id=%s
    """, (user_id,))
    
    orphanage = cur.fetchone()
    cur.close()

    return render_template("orphanage_dashboard.html", orphanage=orphanage)
@app.route('/donor')
def donor_dashboard():

    if session.get('role') != 'donor':
        return "Unauthorized"

    location = request.args.get('location')
    category = request.args.get('category')
    sort = request.args.get('sort')

    query = "SELECT * FROM needs WHERE status='Approved'"
    params = []

    if location:
        query += " AND location LIKE %s"
        params.append(f"%{location}%")

    if category:
        query += " AND category=%s"
        params.append(category)

    if sort == "latest":
        query += " ORDER BY id DESC"
    elif sort == "oldest":
        query += " ORDER BY id ASC"

    cur = mysql.connection.cursor()
    donor_id = session.get('user_id')

    # Total Donations count
    cur.execute("SELECT COUNT(*) FROM donations WHERE donor_id=%s AND status='Approved'", (donor_id,))
    total_donations = cur.fetchone()[0]

    # Total Amount
    cur.execute("SELECT SUM(payment) FROM donations WHERE donor_id=%s AND status='Approved'", (donor_id,))
    total_amount = cur.fetchone()[0]

    if total_amount is None:
        total_amount = 0
    cur.execute(query, tuple(params))
    needs = cur.fetchall()
    cur.close()

    return render_template("donardashboard.html",
                       name=session.get('name'),
                       needs=needs,
                       total_donations=total_donations,
                       total_amount=total_amount)

@app.route('/payment', methods=['GET'])
def payment():

    if session.get('role') != 'donor':
        return "Unauthorized"

    qr_file = session.get('qr_file')
    total_amount = session.get('total_amount')

    return render_template('payment.html', qr_file=qr_file, amount=total_amount)
from datetime import datetime
@app.route('/upload_payment', methods=['POST'])
def upload_payment():

    import mysql.connector

    # Session values
    category = (session.get('category') or "").lower()
    quantity = int(session.get('donate_qty', 1))
    donor_name = session.get('name')
    address = session.get('address')
    phone = session.get('phone')

    fixed_prices = {
        "food": 100,
        "clothes": 500,
        "stationary": 200,
        "shoes": 500,
        "books": 300
    }

    expected_amount = fixed_prices.get(category, 0) * quantity

    # Form data
    paid_amount = request.form.get('paid_amount')
    transaction_id = request.form.get('transaction_id')

    # Validation
    if not paid_amount or not transaction_id:
        return "All fields are required"

    try:
        paid_amount = float(paid_amount)
    except:
        return "Invalid amount"

    if paid_amount != expected_amount:
        return f"Amount mismatch. Expected ₹{expected_amount}"

    if len(transaction_id) < 8:
        return "Invalid Transaction ID"

    # MySQL Connection
    conn = mysql.connector.connect(
        host="localhost",
        user="root",
        password="Paramesh@1234",
        database="careconnect1"
    )

    cur = conn.cursor()

    cur.execute("""
        INSERT INTO donations
        (donor_name, address, phone, quantity, payment, status, category, transaction_id)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s)
    """, (
        donor_name,
        address,
        phone,
        quantity,
        expected_amount,
        "Pending",
        category,
        transaction_id
    ))

    conn.commit()
    conn.close()

    return "Payment Submitted Successfully. Waiting for Admin Approval."
@app.route('/admin_donations')
def admin_donations():

    if session.get('role') != 'admin':
        return "Unauthorized"

    cur = mysql.connection.cursor()
    cur.execute("SELECT * FROM donations WHERE status='Pending'")
    donations = cur.fetchall()
    cur.close()

    return render_template("admin_donations.html", donations=donations)
@app.route('/approve_donation/<int:id>')
def approve_donation(id):
    cur = mysql.connection.cursor()
    cur.execute("UPDATE donations SET status='Approved' WHERE id=%s", (id,))
    mysql.connection.commit()
    cur.close()
    return redirect('/admin_donations')


@app.route('/reject_donation/<int:id>')
def reject_donation(id):
    cur = mysql.connection.cursor()
    cur.execute("UPDATE donations SET status='Rejected' WHERE id=%s", (id,))
    mysql.connection.commit()
    cur.close()
    return redirect('/admin_donations')
# Admin orphanage verification page

# ----------------- SEND MAIL FUNCTION -----------------
def send_mail(to_email, subject, body):
    msg = Message(
        subject, 
        sender=app.config['MAIL_USERNAME'], 
        recipients=[to_email]
    )
    msg.body = body
    mail.send(msg)
from flask import flash, redirect, url_for, session

@app.route('/payment_done', methods=['POST'])
@app.route('/payment_done', methods=['POST'])
@app.route('/payment_done', methods=['POST'])
def payment_done():

    if session.get('role') != 'donor':
        return "Unauthorized"

    need_id = session.get('need_id')
    qty = session.get('donate_qty')
    donor_id = session.get('user_id')
    amount = session.get('total_amount')

    transaction_id = request.form.get('transaction_id')

    cur = mysql.connection.cursor()

    # ✅ Save donation
    cur.execute("""
        INSERT INTO donations
        (donor_id, need_id, quantity, payment, status, transaction_id, donation_date)
        VALUES (%s,%s,%s,%s,%s,%s,NOW())
    """, (donor_id, need_id, qty, amount, 'Approved', transaction_id))

    # ✅ Reduce quantity
    cur.execute("""
        UPDATE needs
        SET quantity = quantity - %s
WHERE id = %s AND quantity >= %s
    """, (qty, need_id ,qty))
    # ✅ Update total donation
    cur.execute("""
    UPDATE total_donation
    SET total_amount = total_amount + %s
    WHERE id = 1
""", (amount,))

    mysql.connection.commit()
    cur.close()

    session.pop('donate_qty', None)
    session.pop('need_id', None)
    session.pop('total_amount', None)

    return render_template("payment_success.html", amount=amount)
@app.route('/orphanage_history')
def orphanage_history():
    cur = mysql.connection.cursor()
    cur.execute("""
        SELECT orphanage_name, email, status, request_date, reject_msg
        FROM orphanage_verification
        ORDER BY request_date DESC
    """)
    history = cur.fetchall()
    cur.close()
    return render_template("orphanage_history.html", history=history)
def activity_log():
    cur = mysql.connection.cursor()
    cur.execute("""
        SELECT admin_name, action, affected_user, timestamp
        FROM admin_activity
        ORDER BY timestamp DESC
    """)
    logs = cur.fetchall()
    cur.close()
    return render_template("activity_log.html", logs=logs)
@app.route('/admin_notifications')
def notifications():
    if session.get('role') != 'admin':
        return "Unauthorized"

    cur = mysql.connection.cursor()
    cur.execute("""
        SELECT id, orphanage_name, request_date 
        FROM orphanage_verification 
        WHERE status='pending'
    """)
    orphanage_requests = cur.fetchall()

    cur.execute("""
        SELECT id, donor_name, category, donation_date 
        FROM donations 
        WHERE status='Pending'
    """)
    donation_requests = cur.fetchall()
    cur.close()

    return render_template(
        "notifications.html",
        orphanage_requests=orphanage_requests,
        donation_requests=donation_requests
    )
if __name__ == "__main__":
    app.run(debug=True)