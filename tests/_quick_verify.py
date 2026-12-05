"""Quick smoke test that adapters can be wired and send events."""
import sys
sys.path.insert(0, "src")  # Ensure src is first in path

from unittest.mock import patch, MagicMock
from liveops.adapters.email_adapter import EmailAdapter as EA

# Mock SMTP to succeed
with patch("smtplib.SMTP") as mock_smtp:
    mock_server = MagicMock()
    mock_smtp.return_value.__enter__.return_value = mock_server
    
    adapter = EA(smtp_host="smtp.example.com", from_addr="liveops@example.com")
    result = adapter.send_event({"type": "alert", "message": "Test"})

print(f"Email send_result.ok={result.ok}, status={getattr(result,'status','N/A')}")