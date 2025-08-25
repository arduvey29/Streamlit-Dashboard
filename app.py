import streamlit as st
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestRegressor
from sklearn.preprocessing import OneHotEncoder
from sklearn.compose import ColumnTransformer
import paramiko
import subprocess
import os
from twilio.rest import Client as TwilioClient
from mailjet_rest import Client as MailjetClient
import telepot
from instagrapi import Client as InstagramClient

# --- Page Configuration ---
st.set_page_config(
    page_title="Ops Dashboard",
    layout="wide",
    initial_sidebar_state="expanded",
)

# --- Custom CSS Styling ---
st.markdown("""
<style>
    /* Main background and text */
    .stApp {
        background-color: #020418;
        color: #E5E7EB;
    }
    /* Sidebar styling */
    .css-1d391kg {
        background-color: rgba(2, 4, 24, 0.8);
        border-right: 1px solid #00ffff;
    }
    .css-1d391kg .st-emotion-cache-16txtl3 {
        color: #00ffff;
    }
    /* Button styling */
    .stButton>button {
        background-color: transparent;
        color: #00ffff;
        border: 1px solid #00ffff;
        transition: all 0.3s ease;
    }
    .stButton>button:hover {
        background-color: #00ffff;
        color: #020418;
        border: 1px solid #00ffff;
    }
    /* Expander styling */
    .st-emotion-cache-p5msec {
        background-color: rgba(0, 255, 255, 0.05);
        border: 1px solid rgba(0, 255, 255, 0.2);
    }
    /* Code block styling */
    .stCodeBlock {
        border: 1px solid rgba(0, 255, 255, 0.2);
    }
</style>
""", unsafe_allow_html=True)


# --- Helper Functions for Operations ---

# Social Media Functions
def send_sms(to_number, body):
    try:
        client = TwilioClient(st.secrets["TWILIO_ACCOUNT_SID"], st.secrets["TWILIO_AUTH_TOKEN"])
        message = client.messages.create(body=body, from_=st.secrets["TWILIO_PHONE_NUMBER"], to=to_number)
        return f"SMS sent successfully! SID: {message.sid}"
    except Exception as e:
        return f"Error sending SMS: {e}"

def make_twilio_call(to_number):
    try:
        client = TwilioClient(st.secrets["TWILIO_ACCOUNT_SID"], st.secrets["TWILIO_AUTH_TOKEN"])
        call = client.calls.create(
            twiml='<Response><Say>Hello! This is a notification from your operations dashboard.</Say></Response>',
            to=to_number,
            from_=st.secrets["TWILIO_PHONE_NUMBER"]
        )
        return f"Call initiated successfully! SID: {call.sid}"
    except Exception as e:
        return f"Error making call: {e}"

def send_email(to_email, subject, body):
    try:
        client = MailjetClient(auth=(st.secrets["MAILJET_API_KEY"], st.secrets["MAILJET_API_SECRET"]), version='v3.1')
        data = {'Messages': [{"From": {"Email": st.secrets["MAILJET_SENDER_EMAIL"], "Name": "Ops Dashboard"}, "To": [{"Email": to_email}], "Subject": subject, "TextPart": body}]}
        result = client.send.create(data=data)
        return f"Email sent! Status: {result.status_code}"
    except Exception as e:
        return f"Error sending email: {e}"

def send_telegram(message):
    try:
        bot = telepot.Bot(st.secrets["TELEGRAM_BOT_TOKEN"])
        bot.sendMessage(st.secrets["TELEGRAM_CHAT_ID"], message)
        return "Telegram message sent successfully."
    except Exception as e:
        return f"Error sending Telegram message: {e}"

def post_to_instagram(username, password, caption, image_path):
    try:
        cl = InstagramClient()
        cl.login(username, password)
        cl.photo_upload(image_path, caption=caption)
        cl.logout()
        return "Photo posted to Instagram successfully."
    except Exception as e:
        return f"Error posting to Instagram: {e}"


# Remote Operations Functions
def run_remote_command(command):
    try:
        client = paramiko.SSHClient()
        client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
        client.connect(
            hostname=st.secrets["SSH_HOST"],
            username=st.secrets["SSH_USERNAME"],
            password=st.secrets["SSH_PASSWORD"],
            port=22
        )
        stdin, stdout, stderr = client.exec_command(command)
        output = stdout.read().decode('utf-8').strip()
        error = stderr.read().decode('utf-8').strip()
        client.close()
        return output if not error else f"Error: {error}"
    except Exception as e:
        return f"Connection or command failed: {e}"

def run_aws_command(command):
    # Set environment variables for this subprocess
    env = os.environ.copy()
    env["AWS_ACCESS_KEY_ID"] = st.secrets["AWS_ACCESS_KEY_ID"]
    env["AWS_SECRET_ACCESS_KEY"] = st.secrets["AWS_SECRET_ACCESS_KEY"]
    env["AWS_DEFAULT_REGION"] = st.secrets["AWS_DEFAULT_REGION"]
    try:
        full_command = f"aws {command}"
        result = subprocess.run(full_command, shell=True, capture_output=True, text=True, env=env, check=True)
        return result.stdout.strip()
    except subprocess.CalledProcessError as e:
        return f"Error executing command: {e.stderr.strip()}"
    except Exception as e:
        return f"An unexpected error occurred: {e}"

# ML Function
def train_startup_model():
    try:
        df = pd.read_csv('50_startup.csv')
        
        # Prepare data
        X = df.iloc[:, :-1]
        y = df.iloc[:, -1]
        
        # One-hot encode the 'State' column
        ct = ColumnTransformer(transformers=[('encoder', OneHotEncoder(), [3])], remainder='passthrough')
        X = ct.fit_transform(X)
        
        X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
        
        # Train model
        model = RandomForestRegressor(n_estimators=100, random_state=42)
        model.fit(X_train, y_train)
        score = model.score(X_test, y_test)
        
        # Create a sample prediction
        sample_data = X_test[0].reshape(1, -1)
        prediction = model.predict(sample_data)

        return score, prediction[0]
    except FileNotFoundError:
        return "Error: 50_startup.csv not found. Please place it in the same folder as the app.", None
    except Exception as e:
        return f"An error occurred during training: {e}", None


# --- UI Layout ---
st.title("🚀 Ops Dashboard")

# Sidebar Navigation
st.sidebar.title("Navigation")
page = st.sidebar.selectbox("Choose an operation", ["Social Media", "Linux", "Docker", "Cloud (AWS)", "Kubernetes", "Machine Learning"])

# --- Page Content ---

if page == "Social Media":
    st.header("📲 Fast Social Media Sender")
    
    with st.expander("Send SMS (Twilio)"):
        sms_to = st.text_input("Recipient Phone Number (e.g., +1234567890)", key="sms_to")
        sms_body = st.text_area("SMS Message", key="sms_body")
        if st.button("Send SMS"):
            if sms_to and sms_body:
                with st.spinner("Sending SMS..."):
                    result = send_sms(sms_to, sms_body)
                    st.success(result)
            else:
                st.warning("Please fill in all fields.")

    with st.expander("Make a Call (Twilio)"):
        call_to = st.text_input("Recipient Phone Number (e.g., +1234567890)", key="call_to")
        if st.button("Make Call"):
            if call_to:
                with st.spinner("Initiating call..."):
                    result = make_twilio_call(call_to)
                    st.success(result)
            else:
                st.warning("Please enter a phone number.")

    with st.expander("Send Email (Mailjet)"):
        email_to = st.text_input("Recipient Email", key="email_to")
        email_subject = st.text_input("Email Subject", key="email_subject")
        email_body = st.text_area("Email Body", key="email_body")
        if st.button("Send Email"):
            if email_to and email_subject and email_body:
                with st.spinner("Sending Email..."):
                    result = send_email(email_to, email_subject, email_body)
                    st.success(result)
            else:
                st.warning("Please fill in all fields.")

    with st.expander("Send Telegram Message"):
        telegram_message = st.text_area("Telegram Message", key="telegram_message")
        if st.button("Send to Telegram"):
            if telegram_message:
                with st.spinner("Sending to Telegram..."):
                    result = send_telegram(telegram_message)
                    st.success(result)
            else:
                st.warning("Please enter a message.")

    with st.expander("Post to Instagram"):
        insta_username = st.text_input("Instagram Username", key="insta_user", value=st.secrets.get("INSTAGRAM_USERNAME", ""))
        insta_password = st.text_input("Instagram Password", type="password", key="insta_pass")
        insta_caption = st.text_area("Instagram Caption", key="insta_caption")
        uploaded_file = st.file_uploader("Choose an image (must be a .jpg)", type="jpg")
        if st.button("Post to Instagram"):
            if uploaded_file is not None and insta_caption and insta_username and insta_password:
                # Save the uploaded file temporarily to post it
                with open("temp_insta_image.jpg", "wb") as f:
                    f.write(uploaded_file.getbuffer())
                
                with st.spinner("Posting to Instagram..."):
                    result = post_to_instagram(insta_username, insta_password, insta_caption, "temp_insta_image.jpg")
                    st.success(result)
                
                # Clean up the temporary file
                os.remove("temp_insta_image.jpg")
            else:
                st.warning("Please provide a username, password, caption, and a JPG image.")


elif page in ["Linux", "Docker", "Kubernetes"]:
    st.header(f"🐧 {page} Operations")
    
    command_prefix = ""
    if page == "Docker":
        command_prefix = "docker "
    elif page == "Kubernetes":
        command_prefix = "kubectl "
        
    command = st.text_input(f"Enter {page} command", f"{command_prefix}ps -a" if page == "Docker" else (f"{command_prefix}get pods" if page == "Kubernetes" else "ls -la"))
    
    if st.button(f"Run {page} Command"):
        full_command = command
        with st.spinner(f"Executing {page} command..."):
            output = run_remote_command(full_command)
            st.code(output, language="bash")

elif page == "Cloud (AWS)":
    st.header("☁️ Cloud (AWS) Operations")
    aws_command = st.text_input("Enter AWS CLI command (without 'aws')", "ec2 describe-instances --output table")
    if st.button("Run AWS Command"):
        with st.spinner("Executing AWS command..."):
            output = run_aws_command(aws_command)
            st.code(output, language="bash")

elif page == "Machine Learning":
    st.header("🧠 Machine Learning on 50 Startups")
    st.write("This tool trains a RandomForest model on the `50_startup.csv` dataset to predict profit.")
    
    if st.button("Train Model and Predict"):
        with st.spinner("Training model... this may take a moment."):
            score, prediction = train_startup_model()
            if prediction is not None:
                st.success(f"Model training complete! R² Score: **{score:.4f}**")
                st.info(f"Example prediction on a sample from the test set: **${prediction:,.2f}**")
            else:
                st.error(score) # Show error message if training failed
