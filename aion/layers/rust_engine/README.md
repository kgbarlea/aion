# Rust Engine Layer (Layer 8)

## Overview

The Rust Engine is the high-performance rendering and computation layer of Aion. Built with Rust and Bevy ECS, it provides:

- **Memory Safety**: Enforced by Rust's ownership model at compile time
- **High Performance**: Real-time rendering, physics simulation, and cross-platform compilation
- **Cross-Platform Support**: Compile once, run on Mobile/Desktop/Web

## Architecture

```
┌─────────────────────────────────────┐
│         Python (Logic Layer)        │
│   - Narrative logic                 │
│   - Game state management           │
│   - AI integration                  │
└──────────────┬──────────────────────┘
               │ Zero-Copy IPC
               ▼
┌─────────────────────────────────────┐
│      Rust Engine (Bevy ECS)         │
│   - Real-time rendering             │
│   - Physics simulation              │
│   - Asset management                │
│   - Input handling                  │
└─────────────────────────────────────┘
```

## Safety Guarantees

The Rust engine enforces safety at multiple levels:

1. **Compile-Time Checks**
   - No null pointer dereferences
   - No data races
   - No buffer overflows
   - No use-after-free errors

2. **Runtime Guards**
   - Resource limits enforcement
   - Memory bounds checking
   - Infinite loop detection

3. **Security Boundaries**
   - Sandboxed plugin system
   - Validated external inputs
   - Secure asset loading

## Usage

### Prerequisites

- Rust 1.70+ installed via [rustup](https://rustup.rs/)
- Python 3.10+ with bridge dependencies

### Building the Engine

```bash
cd aion/layers/rust_engine
cargo build --release
```

### Running with Python Bridge

```python
from aion.layers.rust_engine import RustEngineBridge

engine = RustEngineBridge()
engine.start()
engine.send_command("load_scene", "main_menu")
```

## Integration with Principle Checker

The Rust engine integrates with Layer 4 (Principle Checker) for automated safety validation:

```python
from aion.layers.principle_checker import PrincipleChecker
from aion.layers.rust_engine.rust_checker import RustSafetyValidator

checker = PrincipleChecker()
rust_validator = RustSafetyValidator()

# Validate Rust code before compilation
result = rust_validator.validate_code(rust_source_code)
if result.passed:
    # Safe to compile
    pass
else:
    # Reject and generate fix prescription
    print(result.violations)
```

## Demo Applications

See `aion/apps/demo_ethical_quest_rust/` for a complete example of a text-based RPG using the Rust engine.

## License

AGPL-3.0 (same as Aion Core)
