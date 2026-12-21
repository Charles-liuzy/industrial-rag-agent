"""API Key 的本地加密存储工具。

使用 Fernet 对称加密。密钥来源优先级：
1. 环境变量 SECRET_KEY
2. data/secret.key 文件（首次运行自动生成）
"""
import base64
import hashlib
import logging
import os
import secrets

from cryptography.fernet import Fernet, InvalidToken

from backend.core.config import get_settings

logger = logging.getLogger(__name__)


def _load_or_create_key() -> bytes:
    settings = get_settings()
    env_key = os.environ.get("SECRET_KEY") or settings.secret_key
    if env_key:
        # 允许用户填任意字符串，规整为 32 字节密钥
        return base64.urlsafe_b64encode(hashlib.sha256(env_key.encode("utf-8")).digest())

    if settings.secret_key_file.exists():
        return settings.secret_key_file.read_bytes().strip()

    key = Fernet.generate_key()
    settings.secret_key_file.write_bytes(key)
    # 限制权限（Windows 上尽力而为）
    try:
        os.chmod(settings.secret_key_file, 0o600)
    except OSError:
        pass
    logger.info("已生成新的 API Key 加密密钥: %s", settings.secret_key_file)
    return key


_fernet: Fernet | None = None


def _get_fernet() -> Fernet:
    global _fernet
    if _fernet is None:
        _fernet = Fernet(_load_or_create_key())
    return _fernet


def encrypt_api_key(plain: str) -> str:
    """加密 API Key，返回可入库的字符串。空值原样返回。"""
    if not plain:
        return ""
    return _get_fernet().encrypt(plain.encode("utf-8")).decode("utf-8")


def decrypt_api_key(cipher: str) -> str:
    """解密 API Key；解密失败返回空串并记录日志（不回显密钥）。"""
    if not cipher:
        return ""
    try:
        return _get_fernet().decrypt(cipher.encode("utf-8")).decode("utf-8")
    except InvalidToken:
        logger.error("API Key 解密失败（密钥可能已更换）")
        return ""


def mask_api_key(plain: str) -> str:
    """返回用于展示的掩码，如 sk-****1234。绝不用于存储。"""
    if not plain:
        return ""
    if len(plain) <= 8:
        return "****"
    return f"{plain[:4]}****{plain[-4:]}"
