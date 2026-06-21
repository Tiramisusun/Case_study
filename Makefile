.PHONY: db-up db-down seed seed-fixture

db-up:
	docker compose up -d db

db-down:
	docker compose down

seed:
	cd backend && pip3 install -q -r requirements.txt && python3 ../scripts/generate_dataset.py

seed-fixture:
	cd backend && pip3 install -q -r requirements.txt && python3 ../scripts/generate_dataset.py --fixture
