// Shutdown dates: https://developers.openai.com/api/docs/deprecations
export const DEFAULT_IMAGE_MODEL = "gpt-image-2.6-sunburst";

const imageModels = [
    { id: "gpt-image-2.6-sunburst" },
    { id: "gpt-image-2.6-flare" },
    { id: "gpt-image-1", shutDown: "Oct 23, 2026" },
    { id: "dall-e-3", shutDown: "May 12, 2026" },
    { id: "dall-e-2", shutDown: "May 12, 2026" },
];

// OpenAI shut down the whole Videos API and has no replacement
const videoModels = [
    { id: "sora-2-pro", shutDown: "Sep 24, 2026" },
    { id: "sora-2", shutDown: "Sep 24, 2026" },
];

const renderOptions = (models) =>
    models.map(({ id, shutDown }) => (
        <option key={id} value={id} disabled={Boolean(shutDown)}>
            {id}
            {id === DEFAULT_IMAGE_MODEL && " (default)"}
            {shutDown && ` (deprecated, shut down ${shutDown})`}
        </option>
    ));

export const imageModelOptions = renderOptions(imageModels);
export const videoModelOptions = renderOptions(videoModels);
