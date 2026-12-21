"""Create Web Push VAPID keys in an ignored Krikbuzz environment file."""
import argparse
from base64 import urlsafe_b64encode
from pathlib import Path
from urllib.parse import urlsplit

from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
from dotenv import dotenv_values, set_key


def encode(raw):
    return urlsafe_b64encode(raw).decode().rstrip('=')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--subject', required=True, help='Contact mailto: address or public HTTPS URL')
    parser.add_argument('--deployment', action='store_true', help='Write deploy/.env instead of root .env')
    args = parser.parse_args()
    subject = urlsplit(args.subject)
    if not ((subject.scheme == 'mailto' and '@' in subject.path) or (subject.scheme == 'https' and subject.hostname)):
        parser.error('Subject must be a contact mailto: address or HTTPS URL')
    root = Path(__file__).resolve().parents[1]
    path = (root / 'deploy' if args.deployment else root) / '.env'
    if not path.is_file():
        parser.error('Create the ignored environment file from its example first')
    existing = dotenv_values(path)
    if existing.get('VAPID_PRIVATE_KEY') or existing.get('VAPID_PUBLIC_KEY'):
        parser.error('VAPID credentials already exist; preserve them for existing subscriptions')
    key = ec.generate_private_key(ec.SECP256R1())
    set_key(path, 'VAPID_PRIVATE_KEY', encode(key.private_numbers().private_value.to_bytes(32, 'big')))
    set_key(path, 'VAPID_PUBLIC_KEY', encode(key.public_key().public_bytes(Encoding.X962, PublicFormat.UncompressedPoint)))
    set_key(path, 'VAPID_SUBJECT', args.subject)
    print('VAPID credentials saved to the ignored environment file.')


if __name__ == '__main__':
    main()
