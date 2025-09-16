help:
	@echo "Available commands:"
	@echo "  run_label_studio			Start the Label Studio container"
	@echo "  run_labelling_container	Start the labelling container"
	@echo "  stop_container				Stop all containers"

run_label_studio:
	@echo "running label studio"
	docker compose up -d event_detection_label_studio

run_labelling_container:
	@echo "running labelling container"
	docker compose up -d event_detection_labelling_container

stop_container:
	@echo "stopping container"
	docker compose down