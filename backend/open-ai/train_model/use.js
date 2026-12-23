const fs = require("fs");
const path = require("path");
const OpenAI = require("openai");
// const util = require('node:util');
const { apiKey } = require("../../secrets");
const openai = new OpenAI({ apiKey });
const componentsPath = path.resolve(__dirname, "../../../frontend/src/components/ai-generated");
const helper = require("../../helper");
const { aiModelNames } = require("../ENUM");

// The fine-tuned gpt-3.5-turbo model was shut down on Oct 23, 2026,
// so its training data is now sent as example messages with each request
const exampleMessages = fs
    .readFileSync(path.join(__dirname, "training_data_components.jsonl"), "utf8")
    .split("\n")
    .filter((line) => line.trim())
    .flatMap((line) => JSON.parse(line).messages);

module.exports = async function use(data) {
    const componentName = data?.name || "Component";
    const componentDescription = data?.description || "Test react component";
    const filePath = path.join(componentsPath, `${componentName}.jsx`);

    try {
        const completion = await openai.chat.completions.create({
            messages: [
                {
                    role: "system",
                    content: `You are a React developer and you are tasked with creating a new component for a website. The component should be a valid React JSX component. The component name should be one of the following ${helper.reactComponentNames.join(
                        ","
                    )} The component should be based on the description provided. Also, it should have the functionality from the example of the same component.`,
                },
                ...exampleMessages,
                {
                    role: "user",
                    content: `This is a ${componentName} React jsx component. Based on the description: ${componentDescription}, generate a valid React JSX component only.`,
                },
            ],
            model: aiModelNames.gpt62Sol,
        });

        let jsxContent = completion.choices[0].message.content;
        jsxContent = jsxContent.trim().replace(/^```jsx\n|```$/g, "");
        // jsxContent = jsxContent.replace(/\n/g, "");

        // the following (insert/replace component) works only locally
        if (fs.existsSync(filePath)) {
            console.log("file exists... deleting content... and inserting new content...");
            fs.writeFile(filePath, "", function () {
                fs.appendFileSync(filePath, jsxContent);
            });
        } else {
            console.log("file does not exist... creating file...");
            fs.writeFileSync(filePath, jsxContent, "utf8");
        }
        //
    } catch (error) {
        console.error("Error training model:", error);
    }
};
