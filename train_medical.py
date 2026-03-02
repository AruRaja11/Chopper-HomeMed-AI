    from unsloth import FastLanguageModel
    import torch
    from datasets import load_dataset
    from trl import SFTTrainer
    from transformers import TrainingArguments
    import os

    # 1. Configuration
    MODEL_NAME = "unsloth/Llama-3.2-1B-Instruct-bnb-4bit" # Or llama3.2:1b
    DATA_PATH = "data/medical_dataset.jsonl"
    OUTPUT_DIR = "models/llama-medical-finetuned"

    # 2. Load Model and Tokenizer
    model, tokenizer = FastLanguageModel.from_pretrained(
        model_name = MODEL_NAME,
        max_seq_length = 2048,
        load_in_4bit = True,
    )

    # 3. Add LoRA Adapters
    model = FastLanguageModel.get_peft_model(
        model,
        r = 16, # Rank
        target_modules = ["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"],
        lora_alpha = 16,
        lora_dropout = 0,
        bias = "none",
        use_gradient_checkpointing = "unsloth",
        random_state = 3407,
    )

    # 4. Prepare Dataset
    def formatting_prompts_func(examples):
        instructions = examples["instruction"]
        inputs       = examples["input"]
        outputs      = examples["output"]
        texts = []
        for instruction, input, output in zip(instructions, inputs, outputs):
            # Format for Llama 3 Instruct
            text = f"<|begin_of_text|><|start_header_id|>system<|end_header_id|>\n\nYou are a helpful home medical assistant. Provide concise, empathetic, and safe home remedies.<|eot_id|><|start_header_id|>user<|end_header_id|>\n\nInstruction: {instruction}\nInput: {input}<|eot_id|><|start_header_id|>assistant<|end_header_id|>\n\n{output}<|eot_id|>"
            texts.append(text)
        return { "text" : texts, }

    dataset = load_dataset("json", data_files=DATA_PATH, split="train")
    dataset = dataset.map(formatting_prompts_func, batched = True,)

    # 5. Training Arguments
    trainer = SFTTrainer(
        model = model,
        tokenizer = tokenizer,
        train_dataset = dataset,
        dataset_text_field = "text",
        max_seq_length = 2048,
        args = TrainingArguments(
            per_device_train_batch_size = 2,
            gradient_accumulation_steps = 4,
            warmup_steps = 5,
            max_steps = 60, # Small number of steps for example
            learning_rate = 2e-4,
            fp16 = not torch.cuda.is_is_bf16_supported(),
            bf16 = torch.cuda.is_is_bf16_supported(),
            logging_steps = 1,
            optim = "adamw_8bit",
            weight_decay = 0.01,
            lr_scheduler_type = "linear",
            seed = 3407,
            output_dir = OUTPUT_DIR,
        ),
    )

    # 6. Train
    print("Starting training...")
    trainer_stats = trainer.train()

    # 7. Save Model
    print(f"Saving model to {OUTPUT_DIR}...")
    model.save_pretrained(OUTPUT_DIR)
    tokenizer.save_pretrained(OUTPUT_DIR)

    print("Fine-tuning complete!")
