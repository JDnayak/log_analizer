import argparse
import requests
import json
import re
import smtplib
from email.message import EmailMessage

SUSPICIOUS_PATTERNS = [
    r"failed password",
    r"invalid user",
    r"authentication failure",
    r"sql injection",
    r"<scripts>",
    r"union select",
    r"dir=\/etc\/passwd",
    r"unexpected end of input",
]

def find_suspicious_lines(log_content):
    suspicious = []
    for line in log_content.splitlines():
        for pattern in SUSPICIOUS_PATTERNS:
            if re.search(pattern, line, re.IGNORECASE):
                suspicious.append(line)
                break
    return suspicious

def calculate_severity(line):
    if "sql" in line.lower():
        return "HIGH"
    elif "failed password" in line.lower():
        return "MEDIUM"
    else:
        return "LOW"

def mail(full_response):
    smtp_server = "smtp.gmail.com"
    smpt_port = 587

    sender_addr = "jdnayakpersonal18@gmail.com"
    receiver_addr = "bibhaprakashini30@gmail.com"
    password = "swql whji qcbi vdwp"

    msg = EmailMessage()
    msg["From"] = sender_addr
    msg["To"] = receiver_addr
    msg["Subject"] = "Log file analysis report"
    msg.set_content(full_response) 

    try:
        with smtplib.SMTP(smtp_server, smpt_port) as server:
            server.ehlo()
            server.starttls()
            server.ehlo()
            server.login(sender_addr, password)
            server.send_message(msg)
        print(f"Sent report to {receiver_addr}")
    except Exception as e:
        print("Error while mailing: ", e)


def analyze_log(file_path, custom_message):
    
    default_message = """
You are a cybersecurity analyst.
Identify suspicious log patterns, attack types, and mitigation steps.
Be direct and technical.
"""
    prompt_message = custom_message if custom_message else default_message

    with open(file_path, 'r') as file:
        log_content = file.read()

    suspicious_lines = find_suspicious_lines(log_content)

    if not suspicious_lines:
        print("No suspicious activity found.")
        return 
    
    compact_log = "\n".join(suspicious_lines)

    payload = {
        "model":"mistral",
        "prompt": f"Analyze these suspicious log entries and explain risks:\n\n{compact_log}\n\n{prompt_message}"
    }

    response = requests.post(
        "http://localhost:11434/api/generate",
        headers={"Content-Type":"application/json"},
        data=json.dumps(payload),
        stream=True
    )

    full_response = " "
    if response.status_code == 200:
        for line in response.iter_lines():
            if line:
                decoded_line = line.decode('utf-8')
                json_response = json.loads(decoded_line)
                if "response" in json_response:
                    full_response += json_response["response"]
                if json_response.get("done") is True:
                    break
        severity = calculate_severity(log_content)
        mail(f"[{severity}] Threat Summary: \n {full_response}")     
        print()
    else:
        print(f"Failed to analyze log file. Status code: {response.status_code}")
        print(response.text)


def main():
    parser = argparse.ArgumentParser(description='Intelligent Log Analyzer')
    parser.add_argument('file',type=str,help='Path to file log')
    parser.add_argument('--message',type=str,help='Custom message to include in the prompt',default=None)

    args = parser.parse_args()
    analyze_log(args.file, args.message)
    
if __name__ == '__main__':
    main()