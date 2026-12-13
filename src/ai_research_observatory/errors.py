"""Domain-specific errors for actionable command-line diagnostics."""


class ObservatoryError(Exception):
    """Base error for invalid project configuration or research inputs."""


class CatalogError(ObservatoryError):
    """A source catalog is invalid or a dataset cannot be loaded safely."""


class AnalysisError(ObservatoryError):
    """An analysis cannot be computed from the declared variables."""
