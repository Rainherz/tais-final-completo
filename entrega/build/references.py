"""Referencias en estilo IEEE. Todas verificadas (editorial, DOI o arXiv) el 12/12/2026; las agregadas, el 15/12/2026.
Se numeran automaticamente por orden de primera cita en el texto."""

REFS = {
    # --- Libro y capitulo de referencia del curso ---
    "ferreira2022": 'F. Ramos Ferreira, J. P. Fernandes y R. Abreu, “Quantum software frameworks for deep learning,” en <i>Quantum Software Engineering</i>, M. A. Serrano, R. Pérez-Castillo y M. Piattini, Eds. Cham, Suiza: Springer, 2022, pp. 281–302, doi: 10.1007/978-3-031-05324-5_15.',
    "serrano2022": 'M. A. Serrano, R. Pérez-Castillo y M. Piattini, Eds., <i>Quantum Software Engineering</i>. Cham, Suiza: Springer, 2022, doi: 10.1007/978-3-031-05324-5.',
    # --- Prediccion de defectos ---
    "menzies2007": 'T. Menzies, J. Greenwald y A. Frank, “Data mining static code attributes to learn defect predictors,” <i>IEEE Trans. Softw. Eng.</i>, vol. 33, no. 1, pp. 2–13, ene. 2007.',
    "lessmann2008": 'S. Lessmann, B. Baesens, C. Mues y S. Pietsch, “Benchmarking classification models for software defect prediction: A proposed framework and novel findings,” <i>IEEE Trans. Softw. Eng.</i>, vol. 34, no. 4, pp. 485–496, jul. 2008.',
    "shepperd2013": 'M. Shepperd, Q. Song, Z. Sun y C. Mair, “Data quality: Some comments on the NASA software defect datasets,” <i>IEEE Trans. Softw. Eng.</i>, vol. 39, no. 9, pp. 1208–1215, sep. 2013, doi: 10.1109/TSE.2013.11.',
    "mccabe1976": 'T. J. McCabe, “A complexity measure,” <i>IEEE Trans. Softw. Eng.</i>, vol. SE-2, no. 4, pp. 308–320, dic. 1976.',
    "halstead1977": 'M. H. Halstead, <i>Elements of Software Science</i>. Nueva York, NY, EE. UU.: Elsevier, 1977.',
    "chicco2020": 'D. Chicco y G. Jurman, “The advantages of the Matthews correlation coefficient (MCC) over F1 score and accuracy in binary classification evaluation,” <i>BMC Genomics</i>, vol. 21, art. 6, 2020.',
    # --- Fundamentos y QML ---
    "nielsen2010": 'M. A. Nielsen e I. L. Chuang, <i>Quantum Computation and Quantum Information</i>, 10th anniv. ed. Cambridge, R. U.: Cambridge Univ. Press, 2010.',
    "preskill2018": 'J. Preskill, “Quantum computing in the NISQ era and beyond,” <i>Quantum</i>, vol. 2, art. 79, 2018, doi: 10.22331/q-2018-08-06-79.',
    "schuld2021book": 'M. Schuld y F. Petruccione, <i>Machine Learning with Quantum Computers</i>, 2nd ed. Cham, Suiza: Springer, 2021.',
    "mitarai2018": 'K. Mitarai, M. Negoro, M. Kitagawa y K. Fujii, “Quantum circuit learning,” <i>Phys. Rev. A</i>, vol. 98, no. 3, art. 032309, 2018.',
    "schuld2021encoding": 'M. Schuld, R. Sweke y J. J. Meyer, “Effect of data encoding on the expressive power of variational quantum-machine-learning models,” <i>Phys. Rev. A</i>, vol. 103, no. 3, art. 032430, 2021.',
    "havlicek2019": 'V. Havlíček <i>et al.</i>, “Supervised learning with quantum-enhanced feature spaces,” <i>Nature</i>, vol. 567, pp. 209–212, 2019.',
    "cerezo2021": 'M. Cerezo <i>et al.</i>, “Variational quantum algorithms,” <i>Nat. Rev. Phys.</i>, vol. 3, pp. 625–644, 2021.',
    "mari2020": 'A. Mari, T. R. Bromley, J. Izaac, M. Schuld y N. Killoran, “Transfer learning in hybrid classical-quantum neural networks,” <i>Quantum</i>, vol. 4, art. 340, 2020.',
    "mcclean2018": 'J. R. McClean, S. Boixo, V. N. Smelyanskiy, R. Babbush y H. Neven, “Barren plateaus in quantum neural network training landscapes,” <i>Nat. Commun.</i>, vol. 9, art. 4812, 2018, doi: 10.1038/s41467-018-07090-4.',
    "tang2019": 'E. Tang, “A quantum-inspired classical algorithm for recommendation systems,” en <i>Proc. 51st Annu. ACM SIGACT Symp. Theory Comput. (STOC)</i>, 2019, pp. 217–228.',
    "bowles2024": 'J. Bowles, S. Ahmed y M. Schuld, “Better than classical? The subtle art of benchmarking quantum machine learning models,” 2024, arXiv:2403.07059.',
    # --- Herramientas ---
    "javadi2024": 'A. Javadi-Abhari <i>et al.</i>, “Quantum computing with Qiskit,” 2024, arXiv:2405.08810.',
    "sahin2025": 'M. E. Sahin <i>et al.</i>, “Qiskit Machine Learning: An open-source library for quantum machine learning tasks at scale on quantum hardware and classical simulators,” 2025, arXiv:2505.17756.',
    "paszke2019": 'A. Paszke <i>et al.</i>, “PyTorch: An imperative style, high-performance deep learning library,” en <i>Adv. Neural Inf. Process. Syst. (NeurIPS)</i>, vol. 32, 2019, pp. 8024–8035.',
    "bergholm2018": 'V. Bergholm <i>et al.</i>, “PennyLane: Automatic differentiation of hybrid quantum-classical computations,” 2018, arXiv:1811.04968.',
    "zhao2023bugs": 'P. Zhao, X. Wu, J. Luo, Z. Li y J. Zhao, “An empirical study of bugs in quantum machine learning frameworks,” en <i>Proc. IEEE Int. Conf. Quantum Softw. (QSW)</i>, 2023; arXiv:2306.06369.',
    # --- QML en ingenieria de software ---
    "nadim2024": 'M. Nadim, M. Hassan, A. K. Mandal y C. K. Roy, “Quantum vs. classical machine learning algorithms for software defect prediction: Challenges and opportunities,” 2024, arXiv:2412.07698.',
    "nadim2025": 'M. Nadim, M. Hassan, A. K. Mandal, C. K. Roy, B. Roy y K. A. Schneider, “Comparative analysis of quantum and classical support vector classifiers for software bug prediction: An exploratory study,” <i>Quantum Mach. Intell.</i>, 2025, doi: 10.1007/s42484-025-00236-w.',
    "mandal2024": 'A. K. Mandal, M. Nadim, C. K. Roy, B. Roy y K. A. Schneider, “Evaluating the performance of a D-Wave quantum annealing system for feature subset selection in software defect prediction,” 2024, arXiv:2410.16469.',
    "anju2024": 'A. J. Anju y J. E. Judith, “Hybrid feature selection method for predicting software defect,” <i>J. Eng. Appl. Sci.</i>, vol. 71, art. 124, 2024, doi: 10.1186/s44147-024-00453-3.',
    "zhou2022": 'X. Zhou <i>et al.</i>, “A new method of software vulnerability detection based on a quantum neural network,” <i>Sci. Rep.</i>, vol. 12, art. 8053, 2022, doi: 10.1038/s41598-022-11227-3.',
    "akter2023scs": 'M. S. Akter <i>et al.</i>, “Software supply chain vulnerabilities detection in source code: Performance comparison between traditional and quantum machine learning algorithms,” 2023, arXiv:2306.08060.',
    "akter2023qnlp": 'M. S. Akter, H. Shahriar y Z. A. Bhuiya, “Automated vulnerability detection in source code using quantum natural language processing,” 2023, arXiv:2303.07525.',
    "zhao2025qbse": 'J. Zhao, “Quantum-based software engineering,” 2025, arXiv:2505.23674.',
    "mandal2025review": 'A. K. Mandal, M. Nadim, C. K. Roy, B. Roy y K. A. Schneider, “Quantum software engineering and potential of quantum computing in software engineering research: A review,” <i>Autom. Softw. Eng.</i>, 2025; arXiv:2502.08925.',
    # --- Agregadas en la version final (verificadas el 15/12/2026: DOI o arXiv) ---
    "feynman1982": 'R. P. Feynman, “Simulating physics with computers,” <i>Int. J. Theor. Phys.</i>, vol. 21, pp. 467–488, 1982, doi: 10.1007/BF02650179.',
    "schuld2019psr": 'M. Schuld, V. Bergholm, C. Gogolin, J. Izaac y N. Killoran, “Evaluating analytic gradients on quantum hardware,” <i>Phys. Rev. A</i>, vol. 99, no. 3, art. 032331, 2019, doi: 10.1103/PhysRevA.99.032331.',
    "broughton2020": 'M. Broughton <i>et al.</i>, “TensorFlow Quantum: A software framework for quantum machine learning,” 2020, arXiv:2003.02989.',
    "cirq2020": 'Quantum AI team and collaborators, “Cirq,” software, Zenodo, 2020, doi: 10.5281/zenodo.4062499.',
    "larose2019": 'R. LaRose, “Overview and comparison of gate level quantum software platforms,” <i>Quantum</i>, vol. 3, art. 130, 2019, doi: 10.22331/q-2019-03-25-130.',
    "schonberger2022": 'M. Schönberger, M. Franz, S. Scherzinger y W. Mauerer, “Peel | Pile? Cross-framework portability of quantum software,” en <i>Proc. IEEE 19th Int. Conf. Softw. Archit. Companion (ICSA-C)</i>, 2022, pp. 164–169, doi: 10.1109/ICSA-C54293.2022.00039.',
    "zimmermann2009": 'T. Zimmermann, N. Nagappan, H. Gall, E. Giger y B. Murphy, “Cross-project defect prediction: A large scale experiment on data vs. domain vs. process,” en <i>Proc. 7th Joint Meeting ESEC/FSE</i>, 2009, pp. 91–100, doi: 10.1145/1595696.1595713.',
    "nadeau2003": 'C. Nadeau e Y. Bengio, “Inference for the generalization error,” <i>Mach. Learn.</i>, vol. 52, no. 3, pp. 239–281, 2003, doi: 10.1023/A:1024068626366.',
    # --- Estadistica ---
    "wilcoxon1945": 'F. Wilcoxon, “Individual comparisons by ranking methods,” <i>Biometrics Bull.</i>, vol. 1, no. 6, pp. 80–83, 1945.',
    "romano2006": 'J. Romano, J. D. Kromrey, J. Coraggio y J. Skowronek, “Appropriate statistics for ordinal level data: Should we really be using t-test and Cohen’s d for evaluating group differences on the NSSE and other surveys?,” presentado en Annu. Meeting Florida Assoc. Institutional Research, 2006.',
}
