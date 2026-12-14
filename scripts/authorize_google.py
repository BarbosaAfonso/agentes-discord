import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from google_auth_oauthlib.flow import InstalledAppFlow

from bot.config import CALENDAR_SCOPES, load_google_paths


def main() -> None:
    credentials_file, token_file = load_google_paths()
    if not credentials_file.exists():
        sys.exit(f"File not found: {credentials_file}")

    flow = InstalledAppFlow.from_client_secrets_file(str(credentials_file), CALENDAR_SCOPES)
    credentials = flow.run_local_server(port=0)
    token_file.write_text(credentials.to_json(), encoding="utf-8")
    print(f"Token saved to {token_file}")


if __name__ == "__main__":
    main()
