import hashlib
import hmac
from django.contrib.auth.backends import ModelBackend
from django.contrib.auth import get_user_model

User = get_user_model()

def verify_legacy_hash(password: str, hashed: str) -> bool:
    """
    Verify legacy Werkzeug/scrypt or pbkdf2 hashes without requiring Flask/Werkzeug.
    Format: scrypt:N:r:p$salt$hash or pbkdf2:sha256:iterations$salt$hash
    """
    if not hashed or '$' not in hashed:
        return False
    try:
        parts = hashed.split('$')
        if len(parts) != 3:
            return False
        
        method_spec, salt, hash_val = parts[0], parts[1], parts[2]
        
        if method_spec.startswith('scrypt:'):
            _, n, r, p = method_spec.split(':')
            derived = hashlib.scrypt(
                password.encode('utf-8'),
                salt=salt.encode('utf-8'),
                n=int(n),
                r=int(r),
                p=int(p),
                maxmem=0x7fffffff
            ).hex()
            return hmac.compare_digest(derived, hash_val)
        
        elif method_spec.startswith('pbkdf2:'):
            _, hash_name, iterations = method_spec.split(':')
            derived = hashlib.pbkdf2_hmac(
                hash_name,
                password.encode('utf-8'),
                salt.encode('utf-8'),
                int(iterations)
            ).hex()
            return hmac.compare_digest(derived, hash_val)
            
    except Exception:
        return False

    return False


class DualAuthBackend(ModelBackend):
    """
    Custom auth backend that supports both Django's built-in password hasher
    and legacy password hashes from Flask. Automatically upgrades password to Django's hasher.
    """
    def authenticate(self, request, username=None, password=None, **kwargs):
        email = kwargs.get('email', username)
        if not email or not password:
            return None
        
        email = email.strip().lower()
        try:
            user = User.objects.get(email=email)
        except User.DoesNotExist:
            return None

        # 1. Try standard Django password check
        if user.check_password(password):
            return user

        # 2. Try legacy Werkzeug/scrypt hash check
        if verify_legacy_hash(password, user.password):
            # Password matches! Upgrade to Django password hash
            user.set_password(password)
            user.save(update_fields=['password'])
            return user

        return None
