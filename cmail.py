import smtplib #sends emails from one system to another system
from email.message import EmailMessage
def send_mail(to,body,subject):
    server=smtplib.SMTP_SSL('smtp.gmail.com',465)#SSL FOR SECURE THE DATA
    server.login('ramyaboyina35@gmail.com','eatm oguo vdbm drjr')
    msg=EmailMessage() #creating obj for EmailMessage format
    msg['FROM']='ramyaboyina35@gmail.com'
    msg['TO']=to
    msg['SUBJECT']=subject
    msg.set_content(body)
    server.send_message(msg)
    server.close()