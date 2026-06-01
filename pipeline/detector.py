class PersonDetector:
    def __init__(self, model_name: str = "yolo11n.pt", confidence: float = 0.25):
        from ultralytics import YOLO

        self.model = YOLO(model_name)
        self.confidence = confidence

    def track_video(self, video_path: str, stream: bool = True):
        return self.model.track(
            source=video_path,
            classes=[0],
            conf=self.confidence,
            tracker="bytetrack.yaml",
            stream=stream,
            persist=True,
            verbose=False,
        )