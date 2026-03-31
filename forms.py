from flask_wtf import FlaskForm
from wtforms import StringField, TextAreaField, PasswordField, SubmitField, SelectField, FileField
from wtforms.validators import DataRequired, Email, Optional, URL


class AdminLoginForm(FlaskForm):
    email = StringField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Password', validators=[DataRequired()])
    submit = SubmitField('Login')


class JobForm(FlaskForm):
    title = StringField('Job Title', validators=[DataRequired()])
    department = StringField('Department', validators=[Optional()])
    location = StringField('Location', validators=[Optional()])
    job_type = SelectField(
        'Job Type',
        choices=[
            ('Full-Time', 'Full-Time'),
            ('Part-Time', 'Part-Time'),
            ('Contract', 'Contract'),
            ('Internship', 'Internship')
        ],
        validators=[DataRequired()]
    )
    description = TextAreaField('Job Description', validators=[DataRequired()])
    requirements = TextAreaField('Requirements', validators=[DataRequired()])
    submit = SubmitField('Create Job')


class ApplicationForm(FlaskForm):
    full_name = StringField('Full Name', validators=[DataRequired()])
    email = StringField('Email', validators=[DataRequired(), Email()])
    phone = StringField('Phone Number', validators=[Optional()])
    linkedin_url = StringField('LinkedIn URL', validators=[Optional(), URL(require_tld=False)])
    cover_letter = TextAreaField('Cover Letter', validators=[Optional()])
    cv_file = FileField('Upload CV', validators=[DataRequired()])
    submit = SubmitField('Submit Application')