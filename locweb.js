import OpenAI from "openai";
import process from "process";

const openai = new OpenAI();
console.log("Starting Web Search process...");

const stream = openai.responses.stream({
    model: "o4-mini",
    tools: [{
        type: "web_search",
        user_location: {
            type: "approximate",
            country: "LB",
            city: "Beirut",
            region: "Beirut"
        }
    }],
    input: "I was affected by the ongoing war in Lebanon and had to evacuate my home. Which schools or buildings are currently open as shelters for displaced people?",
});

for await (const chunk of stream) {
    if (chunk.type === "response.output_text.delta") {
        process.stdout.write(chunk.delta);
    } else if (chunk.type === "response.output_item.added") {
        if (chunk.item.type === "reasoning") {
            process.stdout.write("\n[System]: Analyzing request...\n");
        } else if (chunk.item.type === "web_search_call") {
            process.stdout.write("\n[System]: Searching the web...\n");
        }
    }
}
process.stdout.write("\n");