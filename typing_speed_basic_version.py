import time

def typing_test():
    test_sentence = "The quick brown fox jumps over the lazy dog"
    print("Typing Speed Test")
    print("-----------------")
    print(f"Type the following sentence:\n\n{test_sentence}\n")

    input("Press Enter when you're ready...")

    start_time = time.time()
    typed_sentence = input("\nStart typing here: ")
    end_time = time.time()

    # Calculate time taken
    time_taken = end_time - start_time

    # Calculate words per minute (WPM)
    word_count = len(typed_sentence.split())
    wpm = (word_count / time_taken) * 60

    # Calculate accuracy 
    correct_chars = sum(1 for i, c in enumerate(typed_sentence) if i < len(test_sentence) and c == test_sentence[i])
    accuracy = (correct_chars / len(test_sentence)) * 100

    print("\nResults:")
    print(f"Time taken: {time_taken:.2f} seconds")
    print(f"Words per minute: {wpm:.2f}")
    print(f"Accuracy: {accuracy:.2f}%")

typing_test()
