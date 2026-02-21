.PHONY: bootstrap backend bot

bootstrap:
	bash scripts/bootstrap.sh

backend:
	bash scripts/run_backend.sh

bot:
	bash scripts/run_bot.sh
