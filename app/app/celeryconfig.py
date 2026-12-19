import os

broker_url = os.environ.get("BROKER_URL", "redis://redis:6379/0")
result_backend = os.environ.get("RESULT_BACKEND", "redis://redis:6379/0")
result_extended = True
task_track_started = True

# keep OTel logging handler on root logger
worker_hijack_root_logger = False
