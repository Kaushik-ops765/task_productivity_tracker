"""Custom exceptions so every kind of failure is handled explicitly."""


class TrackerError(Exception):
    """Base class for all application errors."""


class ValidationError(TrackerError):
    """User input or a record violates a rule."""


class TaskNotFoundError(TrackerError):
    """No task exists with the requested ID."""


class StorageError(TrackerError):
    """The data file cannot be read or written."""


class AnalysisError(TrackerError):
    """Analysis cannot be performed (e.g. no data)."""
