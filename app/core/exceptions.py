from fastapi import HTTPException, status


class MassarException(HTTPException):
    """Base exception for Massar+ API."""
    def __init__(self, status_code: int, code: str, message: str, field: str | None = None):
        detail = {"code": code, "message": message, "status": status_code}
        if field:
            detail["field"] = field
        super().__init__(status_code=status_code, detail=detail)


# ── Auth ───────────────────────────────────────────────────────────────────────
class AuthRequired(MassarException):
    def __init__(self):
        super().__init__(status.HTTP_401_UNAUTHORIZED, "AUTH_REQUIRED", "Authentication required.")


class InvalidCredentials(MassarException):
    def __init__(self):
        super().__init__(status.HTTP_401_UNAUTHORIZED, "INVALID_CREDENTIALS", "Invalid email or password.")


class TokenExpired(MassarException):
    def __init__(self):
        super().__init__(status.HTTP_401_UNAUTHORIZED, "TOKEN_EXPIRED", "Your session has expired. Please log in again.")


class Forbidden(MassarException):
    def __init__(self):
        super().__init__(status.HTTP_403_FORBIDDEN, "FORBIDDEN", "You don't have permission to perform this action.")


# ── User ───────────────────────────────────────────────────────────────────────
class EmailAlreadyExists(MassarException):
    def __init__(self):
        super().__init__(status.HTTP_409_CONFLICT, "EMAIL_EXISTS", "An account with this email already exists.")


class UserNotFound(MassarException):
    def __init__(self):
        super().__init__(status.HTTP_404_NOT_FOUND, "USER_NOT_FOUND", "User not found.")


# ── Onboarding ─────────────────────────────────────────────────────────────────
class SessionNotFound(MassarException):
    def __init__(self):
        super().__init__(status.HTTP_404_NOT_FOUND, "SESSION_NOT_FOUND", "No onboarding session found. Please start from step 1.")


class SessionExpired(MassarException):
    def __init__(self):
        super().__init__(status.HTTP_410_GONE, "SESSION_EXPIRED", "Your onboarding session has expired. Please start again.")


class StepNotReady(MassarException):
    def __init__(self, required_step: int):
        super().__init__(
            status.HTTP_400_BAD_REQUEST,
            "STEP_NOT_READY",
            f"Please complete step {required_step} before proceeding."
        )


# ── AI Jobs ────────────────────────────────────────────────────────────────────
class JobNotFound(MassarException):
    def __init__(self):
        super().__init__(status.HTTP_404_NOT_FOUND, "JOB_NOT_FOUND", "AI job not found.")


class JobFailed(MassarException):
    def __init__(self):
        super().__init__(status.HTTP_502_BAD_GATEWAY, "AI_FAILED", "The AI processing pipeline encountered an error.")


class OnboardingIncomplete(MassarException):
    def __init__(self):
        super().__init__(
            status.HTTP_400_BAD_REQUEST,
            "ONBOARDING_INCOMPLETE",
            "Please complete all 5 onboarding steps before triggering AI processing."
        )


# ── Geo ────────────────────────────────────────────────────────────────────────
class WilayaNotFound(MassarException):
    def __init__(self):
        super().__init__(status.HTTP_404_NOT_FOUND, "WILAYA_NOT_FOUND", "Wilaya not found.")


# ── Generic ────────────────────────────────────────────────────────────────────
class NotFound(MassarException):
    def __init__(self, resource: str = "Resource"):
        super().__init__(status.HTTP_404_NOT_FOUND, "NOT_FOUND", f"{resource} not found.")


class RateLimited(MassarException):
    def __init__(self):
        super().__init__(status.HTTP_429_TOO_MANY_REQUESTS, "RATE_LIMITED", "Too many requests. Please slow down.")
