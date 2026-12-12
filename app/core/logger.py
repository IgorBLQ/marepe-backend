import logging

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)

# httpx logs each request URL at INFO; Supabase filters in those URLs
# contain e-mails and user ids.
logging.getLogger("httpx").setLevel(logging.WARNING)

logger = logging.getLogger("app")
