import { useEffect, useRef, useState } from "react";

// Records the microphone and returns a transcript through the backend.
// Props:
//   transcribe(blob) -> Promise<string>   uploads the audio to POST /api/v1/transcribe
//   onTranscript(text)                    called with the recognized text
//   disabled                              disable the button (e.g. while submitting)
// Styling is minimal on purpose: adapt the class names to the project's CSS.

const MAX_SECONDS = 120;

function pickMimeType() {
  if (!window.MediaRecorder) return "";
  const candidates = ["audio/webm;codecs=opus", "audio/webm", "audio/mp4"];
  return candidates.find((t) => MediaRecorder.isTypeSupported(t)) || "";
}

function formatTime(total) {
  const m = Math.floor(total / 60);
  const s = String(total % 60).padStart(2, "0");
  return `${m}:${s}`;
}

export default function VoiceRecorder({ transcribe, onTranscript, disabled = false }) {
  const [status, setStatus] = useState("idle"); // idle | recording | processing
  const [seconds, setSeconds] = useState(0);
  const [error, setError] = useState("");

  const recorderRef = useRef(null);
  const chunksRef = useRef([]);
  const streamRef = useRef(null);
  const timerRef = useRef(null);

  function releaseMic() {
    clearInterval(timerRef.current);
    streamRef.current?.getTracks().forEach((track) => track.stop());
    streamRef.current = null;
  }

  // release the microphone if the component unmounts mid-recording
  useEffect(() => releaseMic, []);

  function stop() {
    if (recorderRef.current && recorderRef.current.state === "recording") {
      recorderRef.current.stop();
    }
  }

  // auto-stop at the time limit
  useEffect(() => {
    if (status === "recording" && seconds >= MAX_SECONDS) stop();
  }, [status, seconds]);

  async function handleStop() {
    releaseMic();
    const type = recorderRef.current?.mimeType || "audio/webm";
    const blob = new Blob(chunksRef.current, { type });
    setStatus("processing");
    try {
      const text = await transcribe(blob);
      onTranscript(text);
    } catch (err) {
      setError(err?.message || "Transcription failed. You can type your answer instead.");
    } finally {
      setStatus("idle");
    }
  }

  async function start() {
    setError("");
    if (!navigator.mediaDevices?.getUserMedia || !window.MediaRecorder) {
      setError("Your browser does not support audio recording. Please type your answer.");
      return;
    }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      streamRef.current = stream;
      const mimeType = pickMimeType();
      const recorder = new MediaRecorder(stream, mimeType ? { mimeType } : undefined);
      chunksRef.current = [];
      recorder.ondataavailable = (event) => {
        if (event.data.size > 0) chunksRef.current.push(event.data);
      };
      recorder.onstop = handleStop;
      recorder.start();
      recorderRef.current = recorder;
      setSeconds(0);
      setStatus("recording");
      timerRef.current = setInterval(() => setSeconds((s) => s + 1), 1000);
    } catch (err) {
      releaseMic();
      setError(
        err?.name === "NotAllowedError"
          ? "Microphone access was blocked. Allow it in the browser and try again."
          : "Could not start the microphone."
      );
    }
  }

  return (
    <div className="voice-recorder">
      {status === "idle" && (
        <button type="button" onClick={start} disabled={disabled}>
          Record answer
        </button>
      )}
      {status === "recording" && (
        <button type="button" onClick={stop}>
          Stop ({formatTime(seconds)})
        </button>
      )}
      {status === "processing" && (
        <button type="button" disabled>
          Transcribing...
        </button>
      )}
      {error && <p role="alert">{error}</p>}
    </div>
  );
}
