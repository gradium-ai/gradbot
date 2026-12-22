# third_party — crates patchés localement

## audiopus_sys 0.2.2 (vendorisé)

- **Provenance** : [crates.io/crates/audiopus_sys](https://crates.io/crates/audiopus_sys) 0.2.2 — checksum `62314a1546a2064e033665d658e88c620a62904be945f8147e6b16c3db9f8651` — licence ISC ; contient le source d'Opus vendorisé (BSD-3-Clause, fichiers COPYING dans `opus/`).
- **Patch appliqué** : `audiopus_sys-cmake-3.5.patch` — `opus/CMakeLists.txt` : `cmake_minimum_required(VERSION 3.1)` → `3.5`. CMake ≥ 4 refuse de configurer les projets déclarant un minimum < 3.5 ; le crate upstream est dormant (dernière publication 2021-04), aucune version corrigée à mettre à jour.
- **Référence** : `[patch.crates-io]` à la fin du `Cargo.toml` racine fait pointer la dépendance transitive (kaudio → … → audiopus_sys) sur cette copie, à l'identique de version (0.2.2).
- **Reproduire** : extraire `audiopus_sys-0.2.2.crate`, puis `git apply third_party/audiopus_sys-cmake-3.5.patch` — le résultat est identique à ce dossier (hormis les marqueurs d'extraction cargo comme `.cargo-ok`).
- **Piège git** : le `.gitignore` imbriqué du crate (`opus/.gitignore`) ignore des motifs (`Makefile`, `config.h`) qui matchent des fichiers **publiés** (`opus/celt/dump_modes/Makefile`, `opus/win32/config.h`) → utiliser `git add -f third_party` lors d'une re-vendorisation, sinon ces fichiers seraient silencieusement exclus du commit.
- **Nettoyage futur** : si une version corrigée d'audiopus_sys est publiée, supprimer ce dossier, la ligne `[patch.crates-io]`, l'entrée `exclude` du `[workspace]`, puis `cargo update -p audiopus_sys`.
- **Historique** : contournements précédents = `pip install 'cmake<4'` en CI (rust-ci + jobs macos), `CMAKE_POLICY_VERSION_MINIMUM=3.5` sur le job wheels Windows de CI.yml, et un patch édité à la main dans le cache cargo local (perdu à chaque fetch — le bug que ce vendor correct). La branche upstream non fusionnée `fork/nvt/env` propose la variante « variable d'environnement » via `.cargo/config.toml`.
