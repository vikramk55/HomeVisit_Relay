"""Application errors contain safe, bounded messages for API clients."""


class AppError(Exception):
    def __init__(self, status: int, message: str) -> None:
        super().__init__(message)
        self.status = status


def require(condition: bool, message: str, status: int = 409) -> None:
    if not condition:
        raise AppError(status, message)
