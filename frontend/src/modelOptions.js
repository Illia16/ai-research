// Renders <option>s for a model list. Models with a shutDown date are shown but can't be selected.
export const renderModelOptions = (models, defaultId) =>
    models.map(({ id, label, shutDown }) => (
        <option key={id} value={id} disabled={Boolean(shutDown)}>
            {label || id}
            {id === defaultId && " (default)"}
            {shutDown &&
                ` (deprecated, ${new Date(shutDown) > new Date() ? "shuts down" : "shut down"} ${shutDown})`}
        </option>
    ));
