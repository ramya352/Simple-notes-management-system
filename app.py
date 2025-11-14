from flask import Flask,request,render_template,redirect,url_for,flash,session, send_file
from flask_session import Session
from otp import genotp
from cmail import send_mail
import mysql.connector
from stoken import endata,dndata
import flask_excel as excel
from io import BytesIO
import mimetypes
import re
mydb=mysql.connector.connect(user='root',password='Admin',host='localhost',database='snmprjdb')
app=Flask(__name__)
excel.init_excel(app)
app.secret_key='code@123'
@app.route('/')
def home():
    return render_template('welcome.html')
@app.route('/register',methods=['GET','POST'])
def register():
    if request.method=='POST':
        username=request.form['username']
        password=request.form['password']
        email_id=request.form['email']
        print(request.form)
        try:
            cursor=mydb.cursor()
            cursor.execute('select count(*) from users where user_email=%s',[email_id])
            count_email=cursor.fetchone()
            cursor.close()
        except Exception as e:
            print(e)
            flash('Database error. Please try again later.')
            return redirect(url_for('register'))
        else:
            if count_email[0]==0:
                gotp=genotp()
                userdata={'username':username,'email':email_id,'password':password,'userotp':gotp}
                subject='OTP verification for SNM App'
                body=f'Your OTP for registering in SNM App is  {gotp} .Please do not share it with anyone.'
                send_mail(to=email_id,body=body,subject=subject)
                return redirect(url_for('otpverify', server_otp=endata(data=userdata)))
            elif count_email[0]==1:
                flash('email id already registered. please give new email.')
    return render_template('register.html')    
@app.route('/otpverify/<server_otp>',methods=['GET','POST'])
def otpverify(server_otp):
    if request.method=='POST':
        user_otp=request.form['otp1']+request.form['otp2']+request.form['otp3']+request.form['otp4']+request.form['otp5']+request.form['otp6']
        try:
            decode_server_otp=dndata(data=server_otp)
        except Exception as e:
            print(e)
            flash('verfy otp failed')
            return redirect(url_for('otpverify', server_otp=server_otp))
        else:
            if user_otp==decode_server_otp['userotp']:
                cursor=mydb.cursor()
                cursor.execute('insert into users (username,user_email,user_password) values (%s,%s,%s)',[decode_server_otp['username'],decode_server_otp['email'],decode_server_otp['password']])
                mydb.commit()
                cursor.close()
                flash('Registration successful! Please login.')
                return redirect(url_for('login'))
            else:
                flash('otp was wrong')
    return render_template('otpverify.html')
@app.route('/login',methods=['GET','POST'])
def login():
    if request.method=='POST':
        login_useremail=request.form['email']
        login_password=request.form['password']
        try:
            cursor=mydb.cursor(buffered=True)
            cursor.execute('select count(*) from users where user_email=%s',[login_useremail])
            email_count=cursor.fetchone()
        except Exception as e:
            print(e)
            flash('could connect to server.')
            return redirect(url_for('login'))
        else:
            if email_count[0]==1:
                cursor.execute('select user_password from users where user_email=%s',[login_useremail])
                stored_password=cursor.fetchone()
                if stored_password[0]==login_password:
                    session['user']=login_useremail
                    return redirect(url_for('dashboard'))
                else:
                    flash('Incorrect password. Please try again.')
                    return redirect(url_for('login'))
            elif email_count[0]==0:
                flash('No email found. Please register first.')      
    return render_template('login.html')
@app.route('/dashboard')
def dashboard():
    return render_template('dashboard.html')
@app.route('/addnotes',methods=['GET','POST'])
def addnotes():
    if session.get('user'):
        if request.method=='POST':
            notes_title=request.form['title']
            notes_description=request.form['description']
            try:
                cursor=mydb.cursor(buffered=True)
                cursor.execute('insert into notesdata(title,description,added_by) values(%s,%s,%s)',[notes_title,notes_description,session.get('user')])
                mydb.commit()
                cursor.close()
            except Exception as e:
                print(e)
                flash('Error while adding notes. Please try again.')
                return redirect(url_for('addnotes'))
            else:
                flash('Notes added successfully!')
        return render_template('addnotes.html')
    else:
        flash('Please login to add notes.')
        return redirect(url_for('login'))
@app.route('/viewallnotes')
def viewallnotes():
    if session.get('user'):
        try:
            cursor=mydb.cursor(buffered=True)
            cursor.execute('select nid,title,created_at from notesdata where added_by=%s',[session.get('user')])
            notes_data=cursor.fetchall()
            print(notes_data)
            cursor.close()
        except Exception as e:
            print(e)
            flash('Error while fetching notes. Please try again.')
            return redirect(url_for('viewallnotes'))
        else:
            return render_template('viewallnotes.html',notesdata=notes_data)
    else:
        flash('Please login to view notes.')
        return redirect(url_for('login'))
@app.route('/viewnotes/<nid>')
def viewnotes(nid):
    if session.get('user'):
        try:
            cursor=mydb.cursor(buffered=True)
            cursor.execute('select title,description,created_at from notesdata where added_by=%s and nid=%s',[session.get('user'),nid])
            notes_data=cursor.fetchone()
            cursor.close()
        except Exception as e:
            print(e)
            flash('Error while fetching note. Please try again.')
            return redirect(url_for('viewallnotes'))
        else:
            return render_template('viewnotes.html',notes_data=notes_data)
    else:
        flash('Please login to view notes.')                                                                                                                                                                                                            
        return redirect(url_for('login'))
@app.route('/delete_note/<nid>')
def delete_note(nid):
    if session.get('user'):
        try:
            cursor=mydb.cursor(buffered=True)
            cursor.execute('delete from notesdata where added_by=%s and nid=%s',[session.get('user'),nid])
            mydb.commit()
            cursor.close()
        except Exception as e:
            print(e)
            flash('Error while deleting note. Please try again.')
            return redirect(url_for('viewallnotes'))
        else:
            flash('Note deleted successfully!')
            return redirect(url_for('viewallnotes'))
    else:
        flash('Please login to delete notes.')
        return redirect(url_for('login'))
@app.route('/update_notes/<nid>',methods=['GET','PUT'])
def update_notes(nid):
    if session.get('user'):
        try:
            cursor=mydb.cursor(buffered=True)
            cursor.execute('select nid,title,description,created_at from notesdata where added_by=%s and nid=%s',[session.get('user'),nid])
            notes_data=cursor.fetchone()
            cursor.close()
        except Exception as e:
            print(e)
            flash('Error while fetching note for update. Please try again.')
            return redirect(url_for('viewallnotes'))
        else:
            if request.method == 'PUT':
                print(request.get_json())
                update_title = request.get_json()['title']
                update_description = request.get_json()['description']
                try:
                    cursor = mydb.cursor(buffered=True)
                    cursor.execute('UPDATE notesdata SET title=%s, description=%s WHERE added_by=%s AND nid=%s',
                    [update_title,update_description,session.get('user'),nid])
                    mydb.commit()
                    cursor.close()
                except Exception as e:
                    print(e)
                    flash('Error while updating note. Please try again.')
                    return redirect(url_for('viewallnotes'))
                else:
                   return 'ok'
            return render_template('updatenotes.html', notes_data=notes_data)
    else:
        flash('Please login to update notes.')
        return redirect(url_for('login'))
@app.route('/getexceldata')
def getexceldata():
    if session.get('user'):
        try:
            cursor=mydb.cursor(buffered=True)
            cursor.execute('select nid,title,description,created_at from notesdata where added_by=%s',[session.get('user')])
            notes_data=cursor.fetchall()
            cursor.close()
        except Exception as e:
            print(e)
            flash('Error while fetching notes for excel. Please try again.')
            return redirect(url_for('viewallnotes'))
        else:
            columns=['Notes_id,Title,Description,Created_at']
            array_data=[list(i) for i in notes_data]
            array_data.insert(0,columns)
            return excel.make_response_from_array(array_data,'xlsx',file_name='my_data')
    else:
        flash('Please login to download notes.')
        return redirect(url_for('login'))
@app.route('/uploadfile',methods=['GET','POST'])
def uploadfile():
    if session.get('user'):
        if request.method=='POST':
            user_filedata=request.files['file']
            file_data=user_filedata.read()
            filename=user_filedata.filename
            try:
                cursor=mydb.cursor(buffered=True)
                cursor.execute('insert into filesdata(filename,filedata,added_by) values(%s,%s,%s)',[filename,file_data,session.get('user')])
                mydb.commit()
                cursor.close()
            except Exception as e:
                print(e)
                flash('Error while uploading file. Please try again.')
                return redirect(url_for('uploadfile'))
            else:
                flash('File uploaded successfully!')
        return render_template('uploadfile.html')
    else:
        flash('Please login to upload notes.')
        return redirect(url_for('login'))
@app.route('/viewallfiles')
def viewallfiles():
    if session.get('user'):
        try:
            cursor=mydb.cursor(buffered=True)
            cursor.execute('select fid,filename,created_at from filesdata where added_by=%s',[session.get('user')])
            files_data=cursor.fetchall()
            cursor.close()
        except Exception as e:
            print(e)
            flash('Error while fetching files. Please try again.')
            return redirect(url_for('dashboard'))
        else:
            return render_template('viewallfiles.html',filesdata=files_data)
    else:
        flash('Please login to view files.')
        return redirect(url_for('login'))
@app.route('/viewfiles/<fid>')
def viewfiles(fid):
    if session.get('user'):
        try:
            cursor=mydb.cursor(buffered=True)
            cursor.execute('select fid, filename,filedata,created_at from filesdata where added_by=%s and fid=%s',[session.get('user'),fid])
            files_data=cursor.fetchone()
            mime_type, encoding = mimetypes.guess_type(files_data[1])
            print(f"Mime Type:{mime_type}")
            print(f"Mime Type:{encoding}")
            print(files_data)
            fdata=BytesIO(files_data[2])
            cursor.close()
        except Exception as e:
            print(e)
            flash('Error while fetching file. Please try again.')
            return redirect(url_for('viewallfiles'))
        else:
            return send_file(fdata,mimetype= mime_type,as_attachment=False,download_name="file_content",)
    else:
        flash('Please login to view file.')                                                                                                                                                                                                            
        return redirect(url_for('login'))
@app.route('/downloadfiledata/<fid>')
def downloadfiledata(fid):
    if session.get('user'):
        try:
            cursor=mydb.cursor(buffered=True)
            cursor.execute('select fid, filename,filedata,created_at from filesdata where added_by=%s and fid=%s',[session.get('user'),fid])
            files_data=cursor.fetchone()
            mime_type, encoding = mimetypes.guess_type(files_data[1])
            print(f"Mime Type:{mime_type}")
            print(f"Mime Type:{encoding}")
            print(files_data)
            fdata=BytesIO(files_data[2])
            cursor.close()
        except Exception as e:
            print(e)
            flash('Error while fetching file. Please try again.')
            return redirect(url_for('viewallfiles'))
        else:
            return send_file(fdata,mimetype= mime_type,download_name="file_content", as_attachment=True)
    else:
        flash('Please login to view file.')                                                                                                                                                                                                            
        return redirect(url_for('login'))
@app.route('/delete_file/<fid>')
def delete_file(fid):
    if session.get('user'):
        try:
            cursor=mydb.cursor(buffered=True)
            cursor.execute('delete from filesdata where added_by=%s and fid=%s',[session.get('user'),fid])
            mydb.commit()
            cursor.close()
        except Exception as e:
            print(e)
            flash('Error while deleting file. Please try again.')
            return redirect(url_for('viewallfiles'))
        else:
            flash('file deleted successfully!')
            return redirect(url_for('viewallfiles'))
    else:
        flash('Please login to delete files.')
        return redirect(url_for('login'))
@app.route('/search',methods=['POST'])
def search():
    if session.get('user'):
        search_data=request.form['q']
        strg=['A-Za-z0-9']
        pattern=re.compile(f'^{strg}',re.IGNORECASE)
        if pattern.match(search_data):
            try:
                cursor=mydb.cursor(buffered=True)
                cursor.execute('select nid,title,created_at from notesdata where added_by=%s and title LIKE %s',[session.get('user'),search_data+'%'])
                snotes_data=cursor.fetchall()
                cursor.close()
            except Exception as e:
                print(e)
                flash('Error while searching notes. Please try again.')
                return redirect(url_for('viewallnotes'))
            else:
                return render_template('viewallnotes.html',notesdata=snotes_data)
        else:
            flash('Invalid search input. Please use alphanumeric characters only.')
            return redirect(url_for('dashboard'))
    else:
        flash('Please login to search notes.')
        return redirect(url_for('login'))
@app.route('/userlogout')
def userlogout():
    if session.get('user'):
        print(session)
        session.pop('user')
        return redirect(url_for('login'))
    else:
        flash('Please login first')
        return redirect(url_for('login'))
@app.route('/forgotpassword',methods=['GET','POST'])
def forgotpassword():
    if request.method=='POST':
        email_id=request.form['email']
        try:
            cursor=mydb.cursor(buffered=True)
            cursor.execute('select count(*) from users where user_email=%s',[email_id])
            count_email=cursor.fetchone()
            cursor.close()
        except Exception as e:
            print(e)
            flash('Could not take user details. Please try again later.')
            return redirect(url_for('login'))
        else:
            if count_email[0]==1:
                subject='Rest link for SNM App forget password'
                body=f"Click the link for {url_for('newpassword',data=endata(email_id),_external=True)}"
                send_mail(to=email_id,subject=subject,body=body)
                flash('successfully send link to your email.')
                return redirect(url_for('forgotpassword'))
            elif count_email[0]==0:
                flash('Email id not found. please register first.')      
    return render_template('forgotpassword.html')  
@app.route('/newpassword/<data>',methods=['GET','PUT'])
def newpassword(data):
    try:
        email_data=dndata(data)
    except Exception as e:
        print(e)
        flash('Invalid or expired link. Please try again.')
        return redirect(url_for('newpassword',data=data))
    else:
        if request.method=='PUT':
            new_password=request.get_json()['password']
            try:
                cursor=mydb.cursor(buffered=True)
                cursor.execute('update users set user_password=%s where user_email=%s',[new_password,email_data])
                mydb.commit()
                cursor.close()
            except Exception as e:
                print(e)
                flash('Error while updating password. Please try again.')
                return redirect(url_for('newpassword',data=data))
            else:
                return 'ok'
        return render_template('newpassword.html',data=data)
             
app.run(use_reloader=True,debug=True)