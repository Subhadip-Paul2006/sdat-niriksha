---
id: foundation.lld
category: foundation
maturity: stable
languages: [python, typescript, go, java, kotlin]
tags: [code-quality, coupling, cohesion, solid]
related: [foundation.hld]
---
# Low-Level Design (LLD)

## Definition
Detailed design of individual modules and classes: interface contracts, data structures, algorithm choices, and dependency injection patterns.

## Why It Matters
Good HLD with bad LLD produces fragile, untestable code. LLD determines maintainability, testability, and extensibility of each component.

## Signals (Presence)
- Interface / protocol definitions separate from implementations
- Dependency injection patterns
- Small, single-responsibility classes/functions
- Clear naming conventions and type annotations

## Signals (Misconfiguration)
- God classes (>500 lines, >10 responsibilities)
- Tight coupling (import chains 4+ levels deep)
- Circular dependencies
- Magic numbers and hardcoded strings

## Anti-Patterns
- Copy-paste code across modules
- Deep inheritance hierarchies (>3 levels)
- Singletons that hold global mutable state
