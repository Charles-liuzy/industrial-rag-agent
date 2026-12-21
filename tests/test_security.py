"""API Key 加解密单元测试。"""
from backend.core.security import decrypt_api_key, encrypt_api_key, mask_api_key


def test_roundtrip():
    key = "sk-test-1234567890abcdef"
    cipher = encrypt_api_key(key)
    assert cipher != key
    assert decrypt_api_key(cipher) == key


def test_empty():
    assert encrypt_api_key("") == ""
    assert decrypt_api_key("") == ""


def test_mask():
    assert mask_api_key("sk-abcdefghijklmnop") == "sk-a****mnop"
    assert mask_api_key("short") == "****"
    assert mask_api_key("") == ""


def test_wrong_key_returns_empty():
    cipher = encrypt_api_key("secret-value-12345")
    # 用错误密钥解密应失败并返回空串，而不是抛出
    from cryptography.fernet import Fernet
    import backend.core.security as sec

    original = sec._fernet
    try:
        sec._fernet = Fernet(Fernet.generate_key())
        assert sec.decrypt_api_key(cipher) == ""
    finally:
        sec._fernet = original
