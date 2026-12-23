const OpenAI = require("openai");
const { apiKey } = require("../secrets");
const openai = new OpenAI({ apiKey });

const helper = require("../helper");

module.exports = async function main(text, aiModel, background, numberOfImages) {
  const payload = {
    prompt: text,
    ...(background && { background: background }),
    model: aiModel,
    moderation: "low",
    n: numberOfImages,
    // output_compression: 100,
    // output_format: "png",
    // partial_images: 0,
    // quality: "auto",
    // size: "auto",
    // stream: false,
    // user: "string",
  };
  console.log('payload', payload);
  const res = await openai.images.generate(payload);
  console.log('res', res);

  // Save each generated image (can be more than 1)
  const savedImgRes = res.data.map((imgData, index) => {
    const savedImgRes = helper.saveImg(imgData.b64_json, "generated-images", text)
    // Use each image's own revised_prompt, or fall back to the first one, or original text
    const prompt = imgData.revised_prompt || res.data[0]?.revised_prompt || text;
    helper.savePrompt(
      savedImgRes.fileName,
      prompt,
      "openai",
      "generated-images",
      {
        aiModel: aiModel,
        imageType: "generated-images",
        ai: "openai",
      }
    );

    return savedImgRes;
  });
  console.log('savedImgRes', savedImgRes);
  return res.data;
};
