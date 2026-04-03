import base64
import hashlib
import re
from urllib.parse import urlparse

from Crypto.Cipher import AES
from Crypto.Random import get_random_bytes


class ObfuscationError(Exception):
    pass


def is_valid_url(url):
    parsed = urlparse(url.strip())
    return parsed.scheme in {"http", "https"} and bool(parsed.netloc)


def _pkcs7_pad(data):
    block_size = AES.block_size
    padding_len = block_size - (len(data) % block_size)
    return data + bytes([padding_len] * padding_len)


def _pkcs7_unpad(data):
    if not data:
        raise ObfuscationError("Invalid encrypted payload.")
    padding_len = data[-1]
    if padding_len < 1 or padding_len > AES.block_size:
        raise ObfuscationError("Invalid encrypted payload.")
    if data[-padding_len:] != bytes([padding_len] * padding_len):
        raise ObfuscationError("Invalid encrypted payload.")
    return data[:-padding_len]


def _normalize_secret(secret):
    # Accept base64-encoded 32-byte secrets; otherwise derive a 32-byte key from text.
    if not secret:
        raise ObfuscationError("Secret key is required for Level 3 de-obfuscation.")

    secret = secret.strip()
    try:
        padding = "=" * (-len(secret) % 4)
        decoded = base64.urlsafe_b64decode(secret + padding)
        if len(decoded) == 32:
            return decoded
    except Exception:
        pass

    return hashlib.sha256(secret.encode("utf-8")).digest()


def generate_secret_key():
    key_bytes = get_random_bytes(32)
    return base64.urlsafe_b64encode(key_bytes).decode("utf-8")


def obfuscate_level_1(url):
    encoded = base64.urlsafe_b64encode(url.encode("utf-8")).decode("utf-8")
    return encoded


def deobfuscate_level_1(obfuscated):
    try:
        padding = "=" * (-len(obfuscated) % 4)
        decoded = base64.urlsafe_b64decode((obfuscated + padding).encode("utf-8"))
        return decoded.decode("utf-8")
    except Exception as exc:
        raise ObfuscationError("Invalid Level 1 payload.") from exc


def _rot13(value):
    def shift_char(ch):
        if "a" <= ch <= "z":
            return chr((ord(ch) - ord("a") + 13) % 26 + ord("a"))
        if "A" <= ch <= "Z":
            return chr((ord(ch) - ord("A") + 13) % 26 + ord("A"))
        return ch

    return "".join(shift_char(ch) for ch in value)


def obfuscate_level_2(url):
    step1 = obfuscate_level_1(url)
    return _rot13(step1)


def deobfuscate_level_2(obfuscated):
    try:
        reversed_rot13 = _rot13(obfuscated)
        return deobfuscate_level_1(reversed_rot13)
    except Exception as exc:
        raise ObfuscationError("Invalid Level 2 payload.") from exc


def obfuscate_level_3(url, secret_key=None):
    generated_key = None
    if not secret_key:
        generated_key = generate_secret_key()
        secret_key = generated_key

    key = _normalize_secret(secret_key)
    iv = get_random_bytes(AES.block_size)
    cipher = AES.new(key, AES.MODE_CBC, iv=iv)
    encrypted = cipher.encrypt(_pkcs7_pad(url.encode("utf-8")))
    payload = base64.urlsafe_b64encode(iv + encrypted).decode("utf-8")
    return payload, generated_key


def deobfuscate_level_3(obfuscated, secret_key):
    try:
        key = _normalize_secret(secret_key)
        padding = "=" * (-len(obfuscated) % 4)
        raw = base64.urlsafe_b64decode((obfuscated + padding).encode("utf-8"))
        if len(raw) < AES.block_size:
            raise ObfuscationError("Invalid Level 3 payload.")

        iv = raw[: AES.block_size]
        encrypted = raw[AES.block_size :]
        cipher = AES.new(key, AES.MODE_CBC, iv=iv)
        decrypted = _pkcs7_unpad(cipher.decrypt(encrypted))
        return decrypted.decode("utf-8")
    except ObfuscationError:
        raise
    except Exception as exc:
        raise ObfuscationError("Invalid Level 3 payload or secret key.") from exc


def obfuscate_url(url, level, secret_key=None):
    if not is_valid_url(url):
        raise ObfuscationError("Please enter a valid HTTP/HTTPS URL.")

    if level == 1:
        return obfuscate_level_1(url), None
    if level == 2:
        return obfuscate_level_2(url), None
    if level == 3:
        return obfuscate_level_3(url, secret_key)
    raise ObfuscationError("Unsupported obfuscation level.")


def deobfuscate_url(obfuscated, level, secret_key=None):
    if not obfuscated or not obfuscated.strip():
        raise ObfuscationError("Obfuscated text is required.")

    data = obfuscated.strip()
    if level == 1:
        return deobfuscate_level_1(data)
    if level == 2:
        return deobfuscate_level_2(data)
    if level == 3:
        return deobfuscate_level_3(data, secret_key)
    raise ObfuscationError("Unsupported de-obfuscation level.")
