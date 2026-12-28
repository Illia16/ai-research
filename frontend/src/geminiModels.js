import { renderModelOptions } from "./modelOptions";

export const DEFAULT_GEMINI_IMAGE_MODEL = "gemini-3.1-flash-image";
export const DEFAULT_GEMINI_VIDEO_MODEL = "veo-3.1-generate-001";

// Shutdown dates:
// https://docs.cloud.google.com/vertex-ai/generative-ai/docs/learn/model-versions
// https://aistudio.google.com/docs/deprecations (preview models)
const geminiImageModels = [
    { id: "gemini-3.1-flash-image", label: "gemini-3.1-flash-image (Nano Banana 2)" },
    { id: "gemini-3-pro-image" },
    { id: "gemini-3.1-flash-lite-image", label: "gemini-3.1-flash-lite-image (1K only)" },
    { id: "gemini-2.5-flash-image", shutDown: "Mar 15, 2027" },
    { id: "gemini-3.1-flash-image-preview", shutDown: "Jun 25, 2026" },
    { id: "gemini-3-pro-image-preview", shutDown: "Jun 25, 2026" },
];

const imagenGenerateModels = [
    { id: "imagen-4.0-generate-001", shutDown: "Jun 30, 2026" },
    { id: "imagen-3.0-generate-002", shutDown: "Jun 30, 2026" },
    { id: "imagen-3.0-generate-001", shutDown: "Jun 30, 2026" },
];

// Google lists it as deprecated and says to move off it before this date
const imagenEditModels = [{ id: "imagen-3.0-capability-001", shutDown: "Jun 30, 2026" }];

const videoModels = [
    { id: "veo-3.1-generate-001" },
    { id: "veo-3.1-fast-generate-001" },
    { id: "veo-3.1-generate-preview", shutDown: "Oct 22, 2026" },
    { id: "veo-3.1-fast-generate-preview", shutDown: "Oct 22, 2026" },
    { id: "veo-3.0-generate-001", shutDown: "Jun 30, 2026" },
    { id: "veo-3.0-fast-generate-001", shutDown: "Jun 30, 2026" },
    { id: "veo-2.0-generate-001", shutDown: "Jun 30, 2026" },
];

export const geminiGenerateImageOptions = renderModelOptions(
    [...geminiImageModels, ...imagenGenerateModels],
    DEFAULT_GEMINI_IMAGE_MODEL
);
export const geminiEditImageOptions = renderModelOptions(
    [...geminiImageModels, ...imagenEditModels],
    DEFAULT_GEMINI_IMAGE_MODEL
);
export const geminiVideoOptions = renderModelOptions(videoModels, DEFAULT_GEMINI_VIDEO_MODEL);
