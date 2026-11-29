import os

port = os.environ.get("PORT", "10000")
bind = f"0.0.0.0:{port}"
workers = 1
threads = 4
timeout = 180
accesslog = "-"
errorlog = "-"
capture_output = True
enable_stdio_inheritance = True
