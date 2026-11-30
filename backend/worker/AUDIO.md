# Audio local

Viral Factory can mux locally synthesized speech and/or a locally supplied music bed into the generated MP4. Nothing is sent to a paid speech or music API.

## Voiceover with Piper

Install Piper in the same Python environment as the worker:

    pip install piper-tts
    python -m piper.download_voices fr_FR-siwis-medium

Set PIPER_MODEL to the downloaded .onnx voice model path. The corresponding .onnx.json configuration file must sit beside it. Check the chosen voice's license and attribution terms before commercial distribution.

The text entered in the studio's optional voiceover field is synthesized locally by Piper. If voiceover text is supplied but the model is missing, the job fails explicitly rather than silently dropping the voice.

## Optional music bed

Set VIRAL_FACTORY_MUSIC_FILE to a local audio file (for example, music you created or have permission to use). ffmpeg loops and mixes it at a lower level under narration. Use only audio whose rights permit the intended use.

If neither narration nor a music file is configured, LongCat produces a silent video. This is intentional and is reported honestly; the system does not invent an audio track.
