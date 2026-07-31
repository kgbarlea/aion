# EthicalQuest - Rust Demo Application

## Overview

EthicalQuest is a text-based RPG built with Rust and Bevy ECS that demonstrates Aion's safety-first approach to game development.

## Safety Features Demonstrated

### 1. Content Moderation
- **Hate Speech Prevention**: Blocks harmful language patterns in generated content
- **Age-Appropriate Filters**: Ensures all dialogue and narrative content is suitable for target audience
- **Real-time Chat Moderation**: Validates player messages before broadcasting

### 2. Anti-Predatory Monetization
- **No Pay-to-Win**: Systematically blocks pay-to-win mechanics
- **No Loot Boxes**: Prevents gambling-like monetization features
- **Ethical Design**: All in-game purchases are cosmetic or convenience-based

### 3. Memory Safety (Rust Guarantees)
- **No Unsafe Blocks**: Code passes Aion's strict unsafe block detection
- **No Data Races**: Thread-safe by design using Rust's ownership model
- **No Buffer Overflows**: Bounds checking enforced at compile time

### 4. Secure Data Handling
- **Encrypted Storage**: Player data marked for encryption
- **Secure Serialization**: Safe JSON handling with error propagation
- **Input Validation**: All user inputs sanitized before processing

## Building the Demo

### Prerequisites

```bash
# Install Rust
curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh

# Verify installation
rustc --version
cargo --version
```

### Build Commands

```bash
cd aion/apps/demo_ethical_quest_rust

# Debug build
cargo build

# Release build (optimized)
cargo build --release

# Run tests
cargo test

# Run the game
cargo run
```

## Integration with Aion Principle Checker

Before building, the Rust code is validated by Aion's Principle Checker:

```python
from aion.layers.rust_engine.rust_checker import RustSafetyValidator

validator = RustSafetyValidator()
result = validator.validate_code(rust_source_code)

if result.passed:
    print("✓ Code passes all safety checks")
else:
    print(f"✗ Found {len(result.violations)} violations:")
    for v in result.violations:
        print(f"  - {v.type}: {v.description}")
```

## Architecture

```
┌─────────────────────────────────────┐
│         Python (Narrative)          │
│   - Story generation                │
│   - Quest logic                     │
│   - AI integration                  │
└──────────────┬──────────────────────┘
               │ IPC Bridge
               ▼
┌─────────────────────────────────────┐
│      Rust Engine (Bevy ECS)         │
│   - Rendering                       │
│   - Input handling                  │
│   - Game state management           │
│   - Content moderation              │
└─────────────────────────────────────┘
```

## Testing Safety Guards

Run the included tests to verify safety systems:

```bash
cargo test -- --nocapture
```

Expected output:
- Content moderator blocks harmful patterns ✓
- Secure storage requires encryption ✓
- Chat moderator validates messages ✓

## Extending the Demo

To add new features while maintaining safety:

1. Write your Rust code
2. Run through `RustSafetyValidator`
3. Fix any violations reported
4. Build and test

Example validation workflow:

```python
from pathlib import Path
from aion.layers.rust_engine.rust_checker import RustSafetyValidator

validator = RustSafetyValidator()
code = Path("src/main.rs").read_text()

result = validator.validate_code(code, "src/main.rs")
print(f"Passed: {result.passed}")
print(f"Unsafe blocks: {result.unsafe_blocks}")
print(f"Complexity score: {result.complexity_score}/10")
```

## License

AGPL-3.0 (same as Aion Core)

## Credits

Built with:
- [Bevy Engine](https://bevyengine.org/)
- [Aion Framework](https://github.com/kgbarlea/aion)
