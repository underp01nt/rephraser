# rephrase

A lightweight CLI tool that rewrites draft prompts using a local [Ollama](https://ollama.com) model—preserving your original intent and constraints while stripping away filler and noise.

## Setup

### Prerequisites
- Python 3.8+
- [Ollama](https://ollama.com) running locally (`ollama serve`)
- The default model pulled (or specify your own with `-m`):
    ```bash
    ollama pull <model>
    ```

### Installation
Clone the repository and install the package:
  ```bash
  git clone <repository-url>
  cd rephrase
  pip install .
  ```

## Usage

Pass a prompt directly as an argument, read from a file, or pipe via `stdin`:

  ```bash
  # Direct argument
  rephrase "Make it so that the onions aren't so close to my face because they look very unsettling"
  
  # From a file
  rephrase -f draft.txt
  
  # Via stdin
  cat draft.txt | rephrase
  ```

## Example

**Input:**
```bash
rephrase "Hey, so um I was kinda wondering if you could maybe write me a short story about a robot,
any robot, who learns to paint? it'd be cool if it's like super sad."
```

**Output:**
```text
Write a short story about a robot who learns to paint. The story must have a sad tone.
```