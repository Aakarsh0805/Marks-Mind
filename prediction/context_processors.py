def auth_context(request):
    """
    Context processor that supplies session and role helpers to templates,
    ensuring 100% compatibility with existing template constructs.
    """
    user = getattr(request, 'user', None)
    if user and user.is_authenticated:
        session_data = {
            'user_id': user.id,
            'user_name': user.name,
            'user_email': user.email,
            'role': getattr(user, 'role', 'student'),
        }
    else:
        session_data = {
            'user_id': request.session.get('user_id'),
            'user_name': request.session.get('user_name'),
            'user_email': request.session.get('user_email'),
            'role': request.session.get('role'),
        }
    
    class SessionHelper:
        def __init__(self, data, real_session):
            self._data = data
            self._session = real_session

        def get(self, key, default=None):
            val = self._data.get(key)
            if val is not None:
                return val
            return self._session.get(key, default)

        def __getitem__(self, key):
            if key in self._data and self._data[key] is not None:
                return self._data[key]
            return self._session[key]

        def __contains__(self, key):
            return (key in self._data and self._data[key] is not None) or (key in self._session)

    return {
        'session': SessionHelper(session_data, request.session),
        'current_user': user if (user and user.is_authenticated) else None,
    }
