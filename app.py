from ai_utils import extract_text_from_cv, calculate_match_score, generate_candidate_summary
import os
from flask_mail import Mail, Message
from werkzeug.utils import secure_filename
from flask import Flask, render_template, redirect, url_for, flash, request, send_from_directory
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from config import Config
from forms import AdminLoginForm, JobForm, ApplicationForm
from openai_utils import generate_ai_candidate_summary, generate_candidate_notification
from models import db, Admin, Job, Applicant, Application, Notification
app = Flask(__name__)
app.config.from_object(Config)

db.init_app(app)
mail = Mail(app)
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'admin_login'
login_manager.login_message_category = 'warning'

ALLOWED_EXTENSIONS = {'pdf', 'doc', 'docx'}


@login_manager.user_loader
def load_user(user_id):
    return Admin.query.get(int(user_id))


def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def send_hr_notification_email(subject, body, recipient=None):
    try:
        recipient_email = recipient or app.config['HR_NOTIFICATION_EMAIL']

        msg = Message(
            subject=subject,
            recipients=[recipient_email],
            body=body
        )
        mail.send(msg)
        print(f"Email sent successfully to {recipient_email}")
    except Exception as e:
        print("Email sending error:", e)
@app.route('/')
def index():
    return render_template('index.html')


@app.route('/about')
def about():
    return render_template('about.html')


@app.route('/services')
def services():
    return render_template('services.html')


@app.route('/jobs')
def jobs():
    all_jobs = Job.query.order_by(Job.posted_at.desc()).all()
    return render_template('jobs.html', jobs=all_jobs)


@app.route('/apply/<int:job_id>', methods=['GET', 'POST'])
def apply(job_id):
    job = Job.query.get_or_404(job_id)
    form = ApplicationForm()

    if form.validate_on_submit():
        file = request.files.get('cv_file')

        if not file or file.filename == '':
            flash('Please upload a CV file.', 'danger')
            return redirect(request.url)

        if not allowed_file(file.filename):
            flash('Only PDF and DOCX files are allowed.', 'danger')
            return redirect(request.url)

        filename = secure_filename(file.filename)
        save_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)

        if os.path.exists(save_path):
            name, ext = os.path.splitext(filename)
            counter = 1
            while os.path.exists(save_path):
                filename = f"{name}_{counter}{ext}"
                save_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
                counter += 1

        file.save(save_path)

        applicant = Applicant(
            full_name=form.full_name.data,
            email=form.email.data,
            phone=form.phone.data,
            linkedin_url=form.linkedin_url.data
        )
        db.session.add(applicant)
        db.session.flush()

        cv_text = extract_text_from_cv(save_path)
        match_score, matched_keywords, keyword_score, semantic_score = calculate_match_score(
            cv_text=cv_text,
            job_requirements=job.requirements,
            job_description=job.description,
            job_title=job.title
        )

        fallback_summary = generate_candidate_summary(
            full_name=form.full_name.data,
            cv_text=cv_text,
            matched_keywords=matched_keywords,
            score=match_score
        )

        ai_summary = generate_ai_candidate_summary(
            full_name=form.full_name.data,
            job_title=job.title,
            cv_text=cv_text,
            job_requirements=job.requirements,
            fallback_summary=fallback_summary
        )

        application = Application(
            applicant_id=applicant.id,
            job_id=job.id,
            cv_filename=filename,
            cover_letter=form.cover_letter.data,
            ai_match_score=match_score,
            ai_summary=ai_summary,
            status="Pending"
        )
        db.session.add(application)
        db.session.flush()

        if match_score >= 60:
            notification_message = generate_candidate_notification(
                full_name=form.full_name.data,
                job_title=job.title,
                match_score=match_score,
                ai_summary=ai_summary
            )

            notification = Notification(
                message=notification_message,
                application_id=application.id,
                is_read=False
            )
            db.session.add(notification)

        if match_score >= 60:
            email_subject = f"Strong Candidate Alert: {form.full_name.data} applied for {job.title}"
        else:
            email_subject = f"New Job Application: {form.full_name.data} for {job.title}"

        email_body = f"""
A new application has been submitted on the Galaway HR platform.

Candidate Name: {form.full_name.data}
Email: {form.email.data}
Phone: {form.phone.data}
LinkedIn: {form.linkedin_url.data or 'Not provided'}

Job Applied For: {job.title}
Match Score: {match_score}%
Status: Pending

AI Summary:
{ai_summary}

CV File:
{filename}
"""

        db.session.commit()
        send_hr_notification_email(email_subject, email_body)

        flash('Application submitted successfully.', 'success')
        return redirect(url_for('jobs'))

    return render_template('apply.html', form=form, job=job)
@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    if current_user.is_authenticated:
        return redirect(url_for('admin_dashboard'))

    form = AdminLoginForm()

    if form.validate_on_submit():
        admin = Admin.query.filter_by(email=form.email.data).first()

        if admin and admin.check_password(form.password.data):
            login_user(admin)
            flash('Login successful.', 'success')
            return redirect(url_for('admin_dashboard'))
        else:
            flash('Invalid email or password.', 'danger')

    return render_template('admin_login.html', form=form)


@app.route('/admin/logout')
@login_required
def admin_logout():
    logout_user()
    flash('You have been logged out.', 'info')
    return redirect(url_for('admin_login'))


@app.route('/admin/dashboard')
@login_required
def admin_dashboard():
    jobs_count = Job.query.count()
    applicants_count = Applicant.query.count()
    applications_count = Application.query.count()

    # ✅ ADD THIS LINE HERE
    unread_notifications = Notification.query.filter_by(is_read=False).count()

    return render_template(
        'admin_dashboard.html',
        jobs_count=jobs_count,
        applicants_count=applicants_count,
        applications_count=applications_count,
        unread_notifications=unread_notifications  # ✅ PASS TO TEMPLATE
    )

@app.route('/admin/jobs/create', methods=['GET', 'POST'])
@login_required
def create_job():
    form = JobForm()

    if form.validate_on_submit():
        job = Job(
            title=form.title.data,
            department=form.department.data,
            location=form.location.data,
            job_type=form.job_type.data,
            description=form.description.data,
            requirements=form.requirements.data
        )
        db.session.add(job)
        db.session.commit()

        flash('Job created successfully.', 'success')
        return redirect(url_for('jobs'))

    return render_template('create_job.html', form=form)


@app.route('/admin/applicants')
@login_required
def applicants():
    all_applications = Application.query.order_by(Application.applied_at.desc()).all()
    return render_template('applicants.html', applications=all_applications)

@app.route('/admin/application/<int:application_id>/shortlist', methods=['POST'])
@login_required
def shortlist_application(application_id):
    application = Application.query.get_or_404(application_id)
    application.status = "Shortlisted"
    db.session.commit()

    email_subject = f"Candidate Shortlisted: {application.applicant.full_name}"
    email_body = f"""
A candidate has been shortlisted on the Galaway HR platform.

Candidate: {application.applicant.full_name}
Email: {application.applicant.email}
Job: {application.job.title}
Match Score: {application.ai_match_score}%

AI Summary:
{application.ai_summary}
"""
    send_hr_notification_email(email_subject, email_body)

    flash('Candidate shortlisted successfully.', 'success')
    return redirect(url_for('applicants'))
@app.route('/admin/application/<int:application_id>/reject', methods=['POST'])
@login_required
def reject_application(application_id):
    application = Application.query.get_or_404(application_id)
    application.status = "Rejected"
    db.session.commit()

    email_subject = f"Candidate Rejected: {application.applicant.full_name}"
    email_body = f"""
A candidate has been rejected on the Galaway HR platform.

Candidate: {application.applicant.full_name}
Email: {application.applicant.email}
Job: {application.job.title}
Match Score: {application.ai_match_score}%
"""
    send_hr_notification_email(email_subject, email_body)

    flash('Candidate rejected successfully.', 'warning')
    return redirect(url_for('applicants'))

@app.route('/admin/notifications')
@login_required
def admin_notifications():
    notifications = Notification.query.order_by(Notification.created_at.desc()).all()
    unread_count = Notification.query.filter_by(is_read=False).count()
    return render_template(
        'notifications.html',
        notifications=notifications,
        unread_count=unread_count
    )


@app.route('/admin/notifications/<int:notification_id>/read', methods=['POST'])
@login_required
def mark_notification_read(notification_id):
    notification = Notification.query.get_or_404(notification_id)
    notification.is_read = True
    db.session.commit()
    flash('Notification marked as read.', 'info')
    return redirect(url_for('admin_notifications'))

@app.route('/admin/application/<filename>/download')
@login_required
def download_cv(filename):
    return send_from_directory(
        app.config['UPLOAD_FOLDER'],
        filename,
        as_attachment=True
    )
if __name__ == '__main__':
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    with app.app_context():
        db.create_all()
    app.run(debug=False, use_reloader=False)