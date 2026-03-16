try:
    from livekit.agents.pipline import VoicePipelineAgent # type: ignore
    print("VoicePipelineAgent available in pipeline")
except ImportError:
    try:
        from livekit.agents import VoicePipelineAgent
        print("VoicePipelineAgent available in root")
    except ImportError:
        print("VoicePipelineAgent NOT available")
