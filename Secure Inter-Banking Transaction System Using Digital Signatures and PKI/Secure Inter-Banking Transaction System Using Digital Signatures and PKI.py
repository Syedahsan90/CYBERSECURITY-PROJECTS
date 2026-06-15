import hashlib
import json
import time
import logging
import threading
import datetime
from concurrent.futures import ThreadPoolExecutor
from cryptography import x509
from cryptography.x509.oid import NameOID
from cryptography.hazmat.primitives.asymmetric import rsa, padding
from cryptography.hazmat.primitives import serialization, hashes
from cryptography.hazmat.primitives.serialization import Encoding
from cryptography.hazmat.backends import default_backend
from cryptography.exceptions import InvalidSignature

# Setup Logging
logging.basicConfig(filename='secure_transaction_audit.log', level=logging.INFO,
                    format='%(asctime)s - %(levelname)s - %(message)s')

# RSA Key Generation
def generate_keys():
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048,
                                           backend=default_backend())
    public_key = private_key.public_key()
    return private_key, public_key

# Sign Data
def sign_data(private_key, data):
    return private_key.sign(
        data,
        padding.PSS(mgf=padding.MGF1(hashes.SHA256()), salt_length=padding.PSS.MAX_LENGTH),
        hashes.SHA256()
    )

# Verify Signature
def verify_signature(public_key, data, signature):
    try:
        public_key.verify(
            signature,
            data,
            padding.PSS(mgf=padding.MGF1(hashes.SHA256()), salt_length=padding.PSS.MAX_LENGTH),
            hashes.SHA256()
        )
        return True
    except InvalidSignature:
        return False

# Certificate Validation
def validate_certificate(cert_bytes):
    try:
        cert = x509.load_pem_x509_certificate(cert_bytes, default_backend())
        return cert.public_key()
    except Exception as e:
        logging.error(f"Certificate validation error: {e}")
        return None

# Nonce Store for Challenge-Response
NONCE_STORE = {}

def generate_nonce(user_id):
    nonce = hashlib.sha256(str(time.time()).encode()).hexdigest()
    NONCE_STORE[user_id] = nonce
    return nonce

def validate_response(user_id, response):
    expected = hashlib.sha256(NONCE_STORE[user_id].encode()).hexdigest()
    return response == expected

# Bank Class
class Bank:
    def __init__(self, name):
        self.name = name
        self.private_key, self.public_key = generate_keys()
        self.certificate = self.generate_self_signed_cert()

    def generate_self_signed_cert(self):
        subject = issuer = x509.Name([
            x509.NameAttribute(NameOID.COUNTRY_NAME, u"PK"),
            x509.NameAttribute(NameOID.STATE_OR_PROVINCE_NAME, u"Punjab"),
            x509.NameAttribute(NameOID.LOCALITY_NAME, u"Lahore"),
            x509.NameAttribute(NameOID.ORGANIZATION_NAME, self.name),
            x509.NameAttribute(NameOID.COMMON_NAME, self.name + ".com"),
        ])
        cert = x509.CertificateBuilder().subject_name(subject)\
            .issuer_name(issuer)\
            .public_key(self.public_key)\
            .serial_number(x509.random_serial_number())\
            .not_valid_before(datetime.datetime.utcnow())\
            .not_valid_after(datetime.datetime.utcnow() + datetime.timedelta(days=365))\
            .add_extension(x509.SubjectAlternativeName([x509.DNSName(u"localhost")]), critical=False)\
            .sign(self.private_key, hashes.SHA256(), default_backend())
        return cert.public_bytes(Encoding.PEM)

    def authenticate_user(self, user_id):
        nonce = generate_nonce(user_id)
        response = hashlib.sha256(nonce.encode()).hexdigest()
        return validate_response(user_id, response)

    def initiate_transaction(self, receiver_bank, user_id, transaction_data):
        if not self.authenticate_user(user_id):
            msg = f"AUTH FAIL: User {user_id} failed authentication."
            logging.warning(msg)
            return msg

        payload = {
            "sender": self.name,
            "receiver": receiver_bank.name,
            "timestamp": time.time(),
            "data": transaction_data,
            "user_id": user_id
        }
        payload_bytes = json.dumps(payload).encode()
        signature = sign_data(self.private_key, payload_bytes)

        return receiver_bank.receive_transaction(payload, signature, self.certificate)

    def receive_transaction(self, payload, signature, sender_certificate):
        public_key = validate_certificate(sender_certificate)
        if not public_key:
            return "INVALID CERT: Certificate not trusted."

        payload_bytes = json.dumps(payload).encode()
        if not verify_signature(public_key, payload_bytes, signature):
            return "INVALID SIGNATURE: Tampered transaction."

        if abs(time.time() - payload["timestamp"]) > 60:
            return "REPLAY ATTACK: Reused or delayed request."

        amount = payload["data"].get("amount", 0)
        if amount > 10000:
            logging.warning(f"FRAUD ALERT: Suspicious transaction by {payload['user_id']} - amount: {amount}")
            return f"Fraud detected: Transaction flagged for manual review."

        logging.info(f"SUCCESS: TXN {payload['sender']} -> {payload['receiver']} | Amount: {amount}")
        return f"Transaction of {amount} from {payload['sender']} to {payload['receiver']} processed successfully."

# Simulation Logic
def simulate_concurrent_transactions(sender, receiver, count=10000):
    def process_txn(i):
        user_id = f"user{i}"
        amount = 5000 + (i % 6000)  # Some above 10000
        txn_data = {"amount": amount, "currency": "USD"}
        result = sender.initiate_transaction(receiver, user_id, txn_data)
        print("\n" + "=" * 60)
        print(f"Transaction #{i+1:05}")
        print(f"User ID     : {user_id}")
        print(f"Amount      : ${amount} USD")
        print(f"From Bank   : {sender.name}")
        print(f"To Bank     : {receiver.name}")
        print(f"Status      : {result}")
        print("=" * 60)

    with ThreadPoolExecutor(max_workers=100) as executor:
        executor.map(process_txn, range(count))

# Main
if __name__ == "__main__":
    bank_a = Bank("BankA")
    bank_b = Bank("BankB")
    simulate_concurrent_transactions(bank_a, bank_b, count=10000)

