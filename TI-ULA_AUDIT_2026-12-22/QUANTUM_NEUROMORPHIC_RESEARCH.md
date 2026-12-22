# QUANTUM / NEUROMORPHIC COMPUTING RESEARCH — TI-ULA v5.1

## 1. Scope and Applicability
Investigation of quantum circuits (Qiskit, PennyLane), neuromorphic architectures (Lava, Brian2), and quantum-classical hybrid methods for document graph provenance, high-dimensional evidence matching, and anomaly detection in legal dossiers.

## 2. Findings
- **Quantum Simulation:** Qiskit and PennyLane run successfully in classical fallback mode (CPU/GPU simulation). Real quantum hardware access requires IBM Quantum or AWS Braket API tokens (not configured).
- **Neuromorphic Computing:** Brian2 and event-based spike processing are suitable for sparse temporal sequence verification but add unnecessary complexity for static legal PDF verification.
- **Application to TI-ULA:** Classical SHA-256 cryptographic verification and pypdf structural merging remain the gold standard for evidence integrity. Quantum hashing/search algorithms (Grover's search) offer theoretical speedups for large decentralized evidence registries once decentralized quantum nodes are accessible.
