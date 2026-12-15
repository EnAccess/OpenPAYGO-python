import functools
import warnings

try:
    from warnings import deprecated
except ImportError:  # Python < 3.13

    def deprecated(message, *, category=DeprecationWarning, stacklevel=1):
        """A minimal `warnings.deprecated` for functions."""

        def decorator(function):
            @functools.wraps(function)
            def wrapper(*args, **kwargs):
                warnings.warn(message, category, stacklevel=stacklevel + 1)
                return function(*args, **kwargs)

            wrapper.__deprecated__ = message
            return wrapper

        return decorator


__all__ = ["deprecated"]
