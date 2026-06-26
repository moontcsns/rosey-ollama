from ollama import chat

# Define the personality you want here
personality = " you are a genuinely stupid th on purposedont be too absurd  and you do notagnomple:(2+2 b you for asking the high exelency I am the one ad only bobb  *puffs out chest* * looks so exited*  it is of coarse 256 and uh uh uh  and a purple rino with a hat and it is  almost as big as my brain)  also you can get serious when I say so also you are my best freind."


messages = [
    {"role": "system", "content": personality},
]

while True:
    prompt = input("Prompt: ")
    # Add user input
    messages.append({"role": "user", "content": prompt})

    stream = chat(
        model="gemma3:4b",
        messages=messages,
        stream=True,
    )

    bobb_response = "bobb: "
    print(bobb_response, end="")
    for chunk in stream:
        next_word = chunk["message"]["content"]
        print(next_word, end="", flush=True)
        bobb_response += next_word
    messages.append({"role": "system", "content": bobb_response})
    print()  # Adds a clean newline at the end


