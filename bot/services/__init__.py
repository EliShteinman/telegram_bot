"""
Services layer - Business logic and orchestration.

This module contains all business logic services that implement the use cases
of the application. Services orchestrate operations across multiple domain
entities and coordinate with infrastructure (databases, external APIs).

Services are:
- Stateless (or manage state explicitly)
- Testable (depend on abstractions via DI)
- Focused (single responsibility per service)
- Observable (comprehensive logging)
"""
