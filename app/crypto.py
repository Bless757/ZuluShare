from cryptography.fernet import Fernet
import os
from pathlib import Path

class FileEncryptor:
    def __init__(self):
        self.key_file = Path("secret.key")
        self.key = self.load_or_generate_key()

    def load_or_generate_key(self):
        """Generate or load encryption key"""
        if self.key_file.exists():
            return self.key_file.read_bytes()
        else:
            key = Fernet.generate_key()
            self.key_file.write_bytes(key)
            return key

    def get_fernet(self):
        return Fernet(self.key)

    def encrypt_file(self, file_path: str, output_path: str = None):
        """Encrypt a file and save it"""
        if output_path is None:
            output_path = file_path + ".encrypted"

        fernet = self.get_fernet()
        
        with open(file_path, "rb") as file:
            file_data = file.read()

        encrypted_data = fernet.encrypt(file_data)

        with open(output_path, "wb") as file:
            file.write(encrypted_data)

        return output_path

    def decrypt_file(self, encrypted_path: str, output_path: str = None):
        """Decrypt a file"""
        if output_path is None:
            output_path = encrypted_path.replace(".encrypted", "")

        fernet = self.get_fernet()
        
        with open(encrypted_path, "rb") as file:
            encrypted_data = file.read()

        decrypted_data = fernet.decrypt(encrypted_data)

        with open(output_path, "wb") as file:
            file.write(decrypted_data)

        return output_path