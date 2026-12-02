import smtplib

gmail = "yourgmail@gmail.com"
app_password = "16digitapppassword"   # space இல்லாம போடணும்

try:
    server = smtplib.SMTP("smtp.gmail.com", 587)
    server.starttls()
    server.login(gmail, app_password)
    print("Login Success ✅")
    server.quit()
except Exception as e:
    print("Error ❌:", e)