"""
app.py

A small Flask web application that hides Christmas messages behind a
Vigenère-style cipher and turns them into QR-code gift tags.
"""
import base64
import io
import os
import urllib.parse

import qrcode
from flask import Flask, render_template, request

app = Flask(__name__, static_folder='images')


def normalize_key(key):
    """
    Turns user input into a usable key: lowercase letters a-z only.

    Args:
        key (str): The raw key as typed by the user.

    Returns:
        str: The cleaned key (may be empty if it contained no letters).
    """
    return "".join(c for c in key.lower() if "a" <= c <= "z")


def _shift_text(text, key, direction):
    """
    Shifts every letter of the text by the matching key letter.

    The key position advances with every character of the text (including
    spaces and punctuation), which keeps links created by version 1.0 valid.

    Args:
        text (str): The text to transform.
        key (str): A normalized key (see normalize_key).
        direction (int): +1 to encrypt, -1 to decrypt.

    Returns:
        str: The transformed text.
    """
    result = []
    for i, char in enumerate(text):
        if "a" <= char.lower() <= "z":
            start = ord("a") if char.islower() else ord("A")
            shift = ord(key[i % len(key)]) - ord("a")
            result.append(chr((ord(char) - start + direction * shift) % 26 + start))
        else:
            result.append(char)
    return "".join(result)


def caesar_encrypt(text, key):
    """
    Encrypts the given text with the key.

    Args:
        text (str): The plain text.
        key (str): A normalized key (see normalize_key).

    Returns:
        str: The encrypted text.
    """
    return _shift_text(text, key, +1)


def caesar_decrypt(text, key):
    """
    Decrypts the given text with the key.

    Args:
        text (str): The encrypted text.
        key (str): A normalized key (see normalize_key).

    Returns:
        str: The decrypted text.
    """
    return _shift_text(text, key, -1)


def generate_qr_code(data):
    """
    Generates a QR code for the given data as an inline PNG data URI.

    Args:
        data (str): The data to be encoded in the QR code.

    Returns:
        str: A data URI that can be used directly as an <img> src.
    """
    qr = qrcode.QRCode(
        error_correction=qrcode.constants.ERROR_CORRECT_L,
        box_size=10,
        border=4,
    )
    qr.add_data(data)
    qr.make(fit=True)

    buffer = io.BytesIO()
    qr.make_image(fill_color="black", back_color="white").save(buffer, format="PNG")
    return "data:image/png;base64," + base64.b64encode(buffer.getvalue()).decode("ascii")


def base_url():
    """
    Returns the public base URL used in generated links.

    BASE_URL wins (e.g. https://xmas.example.org). Without it the legacy IP
    variable is used (http://<IP>:5000), otherwise the URL of the request.
    """
    if os.environ.get("BASE_URL"):
        return os.environ["BASE_URL"].rstrip("/")
    if os.environ.get("IP"):
        return f"http://{os.environ['IP']}:5000"
    return request.url_root.rstrip("/")


def generate_url(text, key):
    """
    Generates the link to the decryption page for the encrypted text.

    Args:
        text (str): The plain text.
        key (str): A normalized key (see normalize_key).

    Returns:
        str: The generated URL (the key is not part of it).
    """
    encrypted_text = caesar_encrypt(text, key)
    return f"{base_url()}/?q={urllib.parse.quote(encrypted_text)}"


@app.route('/')
def index():
    """
    Decryption page.

    Returns:
        str: The rendered HTML template.
    """
    key = request.args.get('key', default='')
    encrypted_text = request.args.get('q', default='')
    decrypted_text = ""
    error = ""

    if key and encrypted_text:
        clean_key = normalize_key(key)
        if clean_key:
            decrypted_text = caesar_decrypt(encrypted_text, clean_key)
        else:
            error = "Der Schlüssel darf nur Buchstaben enthalten."

    return render_template('index.html', key=key, encrypted_text=encrypted_text,
                           decrypted_text=decrypted_text, error=error)


@app.route('/encrypt')
def encrypt():
    """
    Encryption page that creates the link and QR code.

    Returns:
        str: The rendered HTML template.
    """
    key = request.args.get('key', default='')
    plain_text = request.args.get('q', default='')
    link_text = ""
    qr_code = ""
    error = ""

    if key and plain_text:
        clean_key = normalize_key(key)
        if clean_key:
            link_text = generate_url(plain_text, clean_key)
            qr_code = generate_qr_code(link_text)
        else:
            error = "Der Schlüssel darf nur Buchstaben enthalten."

    return render_template('encrypt.html', link_text=link_text, plain_text=plain_text,
                           key=key, qr_code=qr_code, error=error)


if __name__ == '__main__':
    app.run(debug=os.environ.get("FLASK_DEBUG") == "1")
