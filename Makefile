SERVER_DIR := apps/server

.PHONY: attachment-retention-test data-model-test help design-fonts-test design-tokens design-tokens-test host-release-manifest-test php-version-test public-artifact-install-test public-info-check public-info-test release-contract-test release-publish-contract-test reverb-capacity-test host-updater-test managed-update-qualification-test self-host-test services-up services-down server-install server-migrate server-serve server-test wiki-sync-dry-run wiki-test

help:
	@printf '%s\n' 'Wayfindr development commands:'
	@printf '%s\n' '  make design-fonts-test  Check the vendored typefaces ship and match their hashes'
	@printf '%s\n' '  make attachment-retention-test'
	@printf '%s\n' '                          Test the attachment-retention capacity harness guards'
	@printf '%s\n' '  make design-tokens      Regenerate the design tokens into both consumers'
	@printf '%s\n' '  make design-tokens-test Check both consumers match packages/design-tokens/tokens.json'
	@printf '%s\n' '  make data-model-test    Check every migrated table is described in the data model'
	@printf '%s\n' '  make php-version-test   Check that every PHP minimum agrees'
	@printf '%s\n' '  make host-release-manifest-test'
	@printf '%s\n' '                          Test clean and dirty host manifest identities'
	@printf '%s\n' '  make public-artifact-install-test'
	@printf '%s\n' '                          Test public release artifacts in Docker (destructive to its evidence project)'
	@printf '%s\n' '  make public-info-check  Check tracked files for sensitive markers'
	@printf '%s\n' '  make public-info-test   Test the public-info boundary guard'
	@printf '%s\n' '  make release-contract-test'
	@printf '%s\n' '                          Check VERSION, CHANGELOG, and the release manifest agree'
	@printf '%s\n' '  make release-publish-contract-test'
	@printf '%s\n' '                          Require frozen notes and history before a tag publishes'
	@printf '%s\n' '  make reverb-capacity-test'
	@printf '%s\n' '                          Test the concurrent-agent capacity harness guards'
	@printf '%s\n' '  make host-updater-test  Test host preparation, protection, and enrollment'
	@printf '%s\n' '  make managed-update-qualification-test  Test the VM harness and evidence gates (synthetic)'
	@printf '%s\n' '  make self-host-test     Test the installer and compose stack (needs Docker)'
	@printf '%s\n' '  make wiki-test          Validate Wiki navigation and authority links'
	@printf '%s\n' '  make wiki-sync-dry-run  Preview docs/wiki against the GitHub Wiki'
	@printf '%s\n' '  make services-up      Start Postgres and Redis'
	@printf '%s\n' '  make services-down    Stop local services'
	@printf '%s\n' '  make server-install   Install Laravel dependencies and create .env'
	@printf '%s\n' '  make server-migrate   Run Laravel migrations'
	@printf '%s\n' '  make server-test      Run the Laravel Pest suite'
	@printf '%s\n' '  make server-serve     Serve Laravel on http://localhost:8000'

# The dashboard and the widget receive the same tokens from one source; the
# widget has no build step, so the generator writes into it directly (ADR 0014).
design-tokens:
	php scripts/generate-design-tokens.php

design-tokens-test:
	scripts/test-design-tokens.sh

# The dashboard serves every byte it renders: a CDN font does not fail loudly
# on a localhost or air-gapped install, it silently renders the system stack.
design-fonts-test:
	scripts/test-design-fonts.sh

public-info-check:
	scripts/check-public-info-boundary.sh

public-info-test:
	scripts/test-public-info-boundary.sh

reverb-capacity-test:
	scripts/test-reverb-agent-capacity.sh

attachment-retention-test:
	scripts/test-attachment-retention-capacity.sh

php-version-test:
	scripts/test-php-version-contract.sh

data-model-test:
	php scripts/test-data-model-coverage.php

release-contract-test:
	php scripts/test-release-contract.php

release-publish-contract-test:
	php scripts/test-release-contract.php --publishing

host-release-manifest-test:
	scripts/test-host-release-manifest.sh

wiki-test:
	scripts/test-wiki-docs.sh

wiki-sync-dry-run: wiki-test
	scripts/sync-github-wiki.sh --dry-run

# The installer is shipped code that operators curl into bash, and two of these
# guard rules the artifact ALSO implements — see docs/development/testing.md.
managed-update-qualification-test:
	bash -n scripts/smoke/m01-amd64/run-source.sh
	bash -n scripts/smoke/m01-amd64/run-two-vms.sh
	bash -n scripts/smoke/m01-amd64/run-restore.sh
	bash -n scripts/smoke/m15-arm64/run-two-vms.sh
	bash -n scripts/smoke/m01-amd64/check-target-preflight.sh scripts/smoke/m01-amd64/verify-preflight-patch.sh
	PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s scripts/smoke/m01-amd64 -p 'test_*.py'
	PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s scripts/smoke/m15-arm64 -p 'test_*.py'
	python3 scripts/test_update_vm_preflight.py
	python3 scripts/test_update_vm_evidence.py
	python3 scripts/test_managed_update_vm.py
	PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s scripts/smoke/m03-amd64 -p 'test_*.py'
	php scripts/smoke/m03-amd64/test_probe_backup_s3.php
	PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s scripts/smoke/m04-amd64 -p 'test_*.py'
	php scripts/smoke/m04-amd64/host-php/test-verify-backup-lib.php
	PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s scripts/smoke/m04-amd64/portainer -p 'test_*.py'
	PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s scripts/smoke/m05-amd64 -p 'test_*.py'
	PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s scripts/smoke/m06-amd64 -p 'test_*.py'
	PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s scripts/smoke/m07-amd64 -p 'test_*.py'
	PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s scripts/smoke/m08-amd64 -p 'test_*.py'
	PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s scripts/smoke/m09-amd64 -p 'test_*.py'
	PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s scripts/smoke/m11-amd64 -p 'test_*.py'
	PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s scripts/smoke/m10-amd64 -p 'test_*.py'
	python3 scripts/smoke/m12-amd64/test-docker-migration-wrapper.py
	PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s scripts/smoke/m12-amd64 -p 'test_*.py'
	PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s scripts/smoke/m14-amd64 -p 'test_*.py'
	PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s scripts/smoke/m13-amd64 -p 'test_*.py'
	PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s scripts/smoke/m15-amd64 -p 'test_*.py'

host-updater-test: managed-update-qualification-test
	python3 scripts/test_managed_update_native_amd64.py
	python3 scripts/test_host_updater.py
	python3 scripts/test_update_operator.py
	python3 scripts/test_updater_enrollment.py
	python3 scripts/test_updater_upgrade.py
	python3 scripts/test_helper_recovery_bridge.py
	python3 scripts/test_helper_bridge_lifecycle.py
	python3 scripts/test_update_protection.py
	python3 scripts/test_update_artifacts.py
	python3 scripts/test_update_apply_contract.py
	python3 scripts/test_update_apply.py
	python3 scripts/test_protection_source_binding.py
	python3 scripts/test_protection_archive.py
	python3 scripts/test-managed-upgrade-entrypoint.py

self-host-test: php-version-test host-release-manifest-test host-updater-test
	bash -n scripts/self-host/install.sh scripts/test-self-host-upgrade.sh scripts/smoke/upgrade-preflight.sh scripts/test-host-release-manifest.sh scripts/test-self-host-release-resolution.sh scripts/smoke/public-artifact-install.sh scripts/smoke/public-artifact-reverify.sh scripts/smoke/disposable-vm-evidence-runner.sh scripts/smoke/support-loop.sh scripts/smoke/reverb-agent-capacity.sh scripts/smoke/attachment-retention-capacity.sh scripts/test-forge-shared-storage-link.sh
	bash -n scripts/smoke/m04-amd64/*.sh scripts/smoke/m04-amd64/portainer/*.sh scripts/smoke/m04-amd64/host-php/*.sh
	scripts/test-disposable-vm-evidence-runner.sh
	scripts/test-self-host-env-generator.sh
	scripts/test-self-host-install-args.sh
	bash scripts/test-self-host-install-project.sh
	scripts/test-self-host-compose-template.sh
	scripts/test-self-host-env-value.sh
	scripts/test-self-host-classification.sh
	scripts/test-self-host-release-resolution.sh
	scripts/test-self-host-upgrade.sh
	scripts/smoke/upgrade-preflight.sh
	scripts/test-forge-shared-storage-link.sh
	scripts/test-widget-bundle.sh

public-artifact-install-test:
	scripts/smoke/public-artifact-install.sh

services-up:
	docker compose up -d postgres redis

services-down:
	docker compose down

server-install:
	cd $(SERVER_DIR) && composer install
	test -f $(SERVER_DIR)/.env || cp $(SERVER_DIR)/.env.example $(SERVER_DIR)/.env
	cd $(SERVER_DIR) && php artisan key:generate --ansi

server-migrate:
	cd $(SERVER_DIR) && php artisan migrate

server-serve:
	cd $(SERVER_DIR) && php artisan serve --host=127.0.0.1 --port=8000

server-test:
	cd $(SERVER_DIR) && composer test
