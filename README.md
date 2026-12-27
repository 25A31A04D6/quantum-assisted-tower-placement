# quantum-assisted-tower-placement
Quantum-Assisted Qos -Aware Cell Tower Placement using Quiskit ,

Team Nexora | Qiskit Fall Fest

Project Overview

This project explores quantum optimization for QoS-aware cellular tower placement. It uses Qiskit, QUBO formulation and the Quantum Approximate Optimization Algorithm (QAOA) to identify suitable tower locations while maximizing population coverage.

Problem Statement

Selecting cell-tower locations is an important challenge in wireless network planning. Poor placement can lead to insufficient population coverage and inefficient infrastructure utilization.

Our project explores how quantum optimization can help identify suitable tower combinations for a fictional city.

Proposed Solution

We developed a prototype consisting of:

- Fictional city with population areas.
- Candidate cell-tower locations.
- Population coverage calculations.
- QUBO-based optimization model.
- QAOA implementation using Qiskit.
- Classical exhaustive-search comparison.
- Graphical representation of results.

Technologies Used

- Python
- Qiskit
- QAOA
- QUBO
- NumPy
- Matplotlib
- Streamlit / Python web application

Experimental Results

Our prototype experiment used:

- 5 population areas
- 3 candidate tower locations
- 930 total population

The selected configuration was:

T1 + T2

Results:

- Population covered: 830
- Total population: 930
- Population coverage: 89.2%

This demonstrates the potential of optimization techniques for cell-tower placement in our simulated scenario.

Project Structure

quantum-assisted-tower-placement/
│
├── QuantumTowerPlanner.ipynb
├── app.py
├── quantum_optimizer.py
├── tower_optimizer.py
├── test_traffic.py
├── README.md
└── requirements.txt

Future Scope

- Test with larger and more realistic city datasets.
- Explore additional candidate tower locations.
- Improve QoS and interference modelling.
- Evaluate quantum optimization on larger problem instances.
- Extend the web application with interactive visualizations.

Team

Team Nexora

Qiskit Fall Fest Project

Acknowledgement

We acknowledge the Qiskit community and IBM Quantum learning resources for supporting our exploration of quantum computing and optimization.
