"""User Interface for AI Smart Text Summarizer

This module creates a modern GUI using CustomTkinter with advanced features.
"""

import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext
import customtkinter as ctk
import threading
import pyperclip
import matplotlib.pyplot as plt
plt.style.use('dark_background')

from summarizer import TextSummarizer
from pdf_reader import PDFReader
from keyword_extractor import KeywordExtractor
from charts import ChartGenerator
from history_manager import HistoryManager
from utils import TextUtils, UIUtils


class SummarizerApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        # Configure window
        self.title("AI Smart Text Summarizer")
        self.geometry("1200x800")
        self.resizable(True, True)

        # Initialize theme
        self.current_theme = "dark"
        ctk.set_appearance_mode(self.current_theme)
        ctk.set_default_color_theme("blue")

        # Initialize components
        self.summarizer = TextSummarizer()
        self.pdf_reader = PDFReader()
        self.keyword_extractor = KeywordExtractor()
        self.history_manager = HistoryManager()
        self.chart_generator = ChartGenerator()

        # Current data
        self.current_text = ""
        self.current_summary = ""
        self.current_keywords = []
        self.keyword_frequencies = []

        # UI state
        self.is_processing = False

        # Build UI
        self._build_ui()

        # Drag-drop disabled (not supported in CustomTkinter)
        # self._setup_drag_drop()

    def _build_ui(self):
        # Create main container
        self.main_container = ctk.CTkFrame(self)
        self.main_container.pack(fill="both", expand=True, padx=10, pady=10)

        # Sidebar
        self.sidebar = ctk.CTkFrame(self.main_container, width=200)
        self.sidebar.pack(side="left", fill="y", padx=(0, 10), pady=0)
        self.sidebar.pack_propagate(False)

        self._build_sidebar()

        # Main content area
        self.content_area = ctk.CTkFrame(self.main_container)
        self.content_area.pack(side="right", fill="both", expand=True)

        # Create different pages
        self.pages = {}
        self.current_page = "main"
        self._build_main_page()
        self._build_history_page()

        self._show_page("main")

    def _build_sidebar(self):
        # Title
        title = ctk.CTkLabel(
            self.sidebar,
            text="AI Summarizer",
            font=ctk.CTkFont(size=16, weight="bold")
        )
        title.pack(pady=(20, 30))

        # Navigation buttons
        nav_buttons = [
            ("📝 Summarize", "main"),
            ("📚 History", "history"),
        ]

        for text, page in nav_buttons:
            btn = ctk.CTkButton(
                self.sidebar,
                text=text,
                command=lambda p=page: self._show_page(p),
                fg_color="transparent",
                text_color=("gray10", "gray90"),
                hover_color=("gray70", "gray30"),
                anchor="w"
            )
            btn.pack(fill="x", padx=10, pady=5)

        # Theme toggle
        self.theme_btn = ctk.CTkButton(
            self.sidebar,
            text="🌙 Dark Mode",
            command=self._toggle_theme,
            fg_color="transparent",
            text_color=("gray10", "gray90"),
            hover_color=("gray70", "gray30")
        )
        self.theme_btn.pack(fill="x", padx=10, pady=(20, 0))

    def _build_main_page(self):
        page = ctk.CTkFrame(self.content_area)
        self.pages["main"] = page

        # Header
        header = ctk.CTkFrame(page, fg_color="transparent")
        header.pack(fill="x", padx=20, pady=(20, 10))

        title = ctk.CTkLabel(
            header,
            text="Text Summarization Dashboard",
            font=ctk.CTkFont(size=24, weight="bold")
        )
        title.pack(side="left")

        # Controls frame
        controls = ctk.CTkFrame(header, fg_color="transparent")
        controls.pack(side="right")

        # Algorithm selection
        self.algorithm_var = ctk.StringVar(value="lsa")
        algo_menu = ctk.CTkOptionMenu(
            controls,
            values=["LSA", "TextRank", "LexRank"],
            variable=self.algorithm_var,
            width=100
        )
        algo_menu.pack(side="left", padx=(0, 10))

        # Length selection
        self.length_var = ctk.StringVar(value="medium")
        length_menu = ctk.CTkOptionMenu(
            controls,
            values=["short", "medium", "long"],
            variable=self.length_var,
            width=80
        )
        length_menu.pack(side="left", padx=(0, 10))

        # Generate button
        self.generate_btn = ctk.CTkButton(
            controls,
            text="🚀 Generate",
            command=self._start_summarization,
            fg_color="#1f6aa5",
            width=100
        )
        self.generate_btn.pack(side="left")

        # Input section
        input_frame = ctk.CTkFrame(page)
        input_frame.pack(fill="x", padx=20, pady=(0, 10))

        input_header = ctk.CTkFrame(input_frame, fg_color="transparent")
        input_header.pack(fill="x", padx=10, pady=(10, 5))

        input_label = ctk.CTkLabel(
            input_header,
            text="📄 Input Text",
            font=ctk.CTkFont(weight="bold")
        )
        input_label.pack(side="left")

        upload_btn = ctk.CTkButton(
            input_header,
            text="📎 Upload",
            command=self.upload_file,
            width=80
        )
        upload_btn.pack(side="right")

        # Text input with scroll
        self.text_input = ctk.CTkTextbox(input_frame, height=120, wrap="word")
        self.text_input.pack(fill="x", padx=10, pady=(0, 10))

        # Word counter
        self.word_counter_label = ctk.CTkLabel(
            input_frame,
            text="Words: 0 | Characters: 0",
            font=ctk.CTkFont(size=10)
        )
        self.word_counter_label.pack(anchor="w", padx=10, pady=(0, 10))

        # Bind text change event
        self.text_input.bind("<KeyRelease>", self._update_word_count)

        # Results section
        results_frame = ctk.CTkFrame(page)
        results_frame.pack(fill="both", expand=True, padx=20, pady=(0, 20))

        # Create tabs for results
        self.tabview = ctk.CTkTabview(results_frame)
        self.tabview.pack(fill="both", expand=True, padx=10, pady=10)

        # Summary tab
        summary_tab = self.tabview.add("📋 Summary")
        self._build_summary_tab(summary_tab)

        # Keywords tab
        keywords_tab = self.tabview.add("🏷️ Keywords")
        self._build_keywords_tab(keywords_tab)

        # Analysis tab
        analysis_tab = self.tabview.add("📊 Analysis")
        self._build_analysis_tab(analysis_tab)

    def _build_summary_tab(self, parent):
        # Summary display
        self.summary_text = ctk.CTkTextbox(parent, wrap="word")
        self.summary_text.pack(fill="both", expand=True, padx=10, pady=(10, 5))

        # Action buttons
        btn_frame = ctk.CTkFrame(parent, fg_color="transparent")
        btn_frame.pack(fill="x", padx=10, pady=(0, 10))

        copy_btn = ctk.CTkButton(
            btn_frame,
            text="📋 Copy",
            command=self._copy_summary,
            width=80
        )
        copy_btn.pack(side="left", padx=(0, 10))

        save_btn = ctk.CTkButton(
            btn_frame,
            text="💾 Save",
            command=self.save_summary,
            width=80
        )
        save_btn.pack(side="left", padx=(0, 10))

        # Stats
        self.summary_stats_label = ctk.CTkLabel(
            btn_frame,
            text="Reading time: 0 min | Compression: 0%",
            font=ctk.CTkFont(size=10)
        )
        self.summary_stats_label.pack(side="right")

    def _build_keywords_tab(self, parent):
        # Keywords display
        self.keywords_text = ctk.CTkTextbox(parent, height=100, wrap="word")
        self.keywords_text.pack(fill="x", padx=10, pady=(10, 5))

        # Chart area
        chart_frame = ctk.CTkFrame(parent)
        chart_frame.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        chart_title = ctk.CTkLabel(
            chart_frame,
            text="Keyword Frequency Chart",
            font=ctk.CTkFont(weight="bold")
        )
        chart_title.pack(pady=(10, 5))

        self.chart_container = ctk.CTkFrame(chart_frame, fg_color="transparent")
        self.chart_container.pack(fill="both", expand=True, padx=10, pady=10)

    def _build_analysis_tab(self, parent):
        # Highlighted text
        highlight_frame = ctk.CTkFrame(parent)
        highlight_frame.pack(fill="x", padx=10, pady=(10, 5))

        highlight_label = ctk.CTkLabel(
            highlight_frame,
            text="🔍 Highlighted Sentences",
            font=ctk.CTkFont(weight="bold")
        )
        highlight_label.pack(anchor="w", padx=10, pady=(10, 5))

        self.highlighted_text = scrolledtext.ScrolledText(
            highlight_frame,
            height=8,
            wrap="word",
            font=("Arial", 10)
        )
        self.highlighted_text.pack(fill="x", padx=10, pady=(0, 10))

        # Statistics
        stats_frame = ctk.CTkFrame(parent, fg_color="transparent")
        stats_frame.pack(fill="x", padx=10, pady=(0, 10))

        self.analysis_stats_label = ctk.CTkLabel(
            stats_frame,
            text="Original: 0 words | Summary: 0 words | Reduction: 0%",
            font=ctk.CTkFont(size=11)
        )
        self.analysis_stats_label.pack(anchor="w")

    def _build_history_page(self):
        page = ctk.CTkFrame(self.content_area)
        self.pages["history"] = page

        # Header
        header = ctk.CTkFrame(page, fg_color="transparent")
        header.pack(fill="x", padx=20, pady=(20, 10))

        title = ctk.CTkLabel(
            header,
            text="📚 Summary History",
            font=ctk.CTkFont(size=20, weight="bold")
        )
        title.pack(side="left")

        clear_btn = ctk.CTkButton(
            header,
            text="🗑️ Clear All",
            command=self._clear_history,
            fg_color="#dc3545"
        )
        clear_btn.pack(side="right")

        # History list
        self.history_frame = ctk.CTkScrollableFrame(page)
        self.history_frame.pack(fill="both", expand=True, padx=20, pady=(0, 20))

        self._load_history_items()

    def _show_page(self, page_name):
        for page in self.pages.values():
            page.pack_forget()
        self.pages[page_name].pack(fill="both", expand=True)

    def _toggle_theme(self):
        self.current_theme = "light" if self.current_theme == "dark" else "dark"
        ctk.set_appearance_mode(self.current_theme)
        theme_icon = "☀️" if self.current_theme == "light" else "🌙"
        theme_text = "Light Mode" if self.current_theme == "light" else "Dark Mode"
        self.theme_btn.configure(text=f"{theme_icon} {theme_text}")

    def _setup_drag_drop(self):
        pass

    def _on_drop(self, event):
        file_path = event.data.strip()
        if file_path.endswith(('.txt', '.pdf')):
            self._load_file(file_path)

    def upload_file(self):
        file_path = filedialog.askopenfilename(
            filetypes=[("Text files", "*.txt"), ("PDF files", "*.pdf")]
        )
        if file_path:
            self._load_file(file_path)

    def _load_file(self, file_path):
        try:
            if file_path.endswith(".txt"):
                with open(file_path, "r", encoding="utf-8") as f:
                    text = f.read()
            elif file_path.endswith(".pdf"):
                text = self.pdf_reader.extract_text(file_path)
            else:
                messagebox.showerror("Error", "Unsupported file type.")
                return

            self.current_text = text
            self.text_input.delete("1.0", tk.END)
            self.text_input.insert("1.0", text)
            self._update_word_count()
            messagebox.showinfo("Success", f"File loaded: {file_path.split('/')[-1]}")

        except Exception as e:
            messagebox.showerror("Error", f"Failed to load file: {str(e)}")

    def _update_word_count(self, event=None):
        text = self.text_input.get("1.0", tk.END).strip()
        words = TextUtils.count_words(text)
        chars = TextUtils.count_characters(text)
        self.word_counter_label.configure(text=f"Words: {words} | Characters: {chars}")

    def _start_summarization(self):
        if self.is_processing:
            return

        text = self.text_input.get("1.0", tk.END).strip()
        if not text:
            messagebox.showwarning("Warning", "Please enter some text first.")
            return

        self.is_processing = True
        self.generate_btn.configure(state="disabled", text="⏳ Processing...")
        self.current_text = text

        # Run in thread
        thread = threading.Thread(target=self._generate_summary_thread)
        thread.daemon = True
        thread.start()

    def _generate_summary_thread(self):
        try:
            algorithm = self.algorithm_var.get().lower()
            length = self.length_var.get()

            # Generate summary
            summary = self.summarizer.summarize(self.current_text, length, algorithm)

            # Extract keywords
            keywords, frequencies = self.keyword_extractor.extract_keywords_with_frequencies(
                self.current_text
            )

            # Update UI in main thread
            self.after(0, lambda: self._update_results(summary, keywords, frequencies, algorithm, length))

        except Exception as e:
            self.after(0, lambda: self._show_error(str(e)))
        finally:
            self.after(0, lambda: self._finish_processing())

    def _update_results(self, summary, keywords, frequencies, algorithm, length):
        self.current_summary = summary
        self.current_keywords = keywords
        self.keyword_frequencies = frequencies

        # Update summary tab
        self.summary_text.delete("1.0", tk.END)
        self.summary_text.insert("1.0", summary)

        # Update keywords tab
        keywords_str = ", ".join(keywords)
        self.keywords_text.delete("1.0", tk.END)
        self.keywords_text.insert("1.0", keywords_str)

        # Update chart
        self.chart_generator.create_keyword_chart(
            keywords[:10], frequencies[:10], self.chart_container
        )

        # Update analysis tab
        self._update_analysis()

        # Add to history
        compression = TextUtils.calculate_compression_ratio(self.current_text, summary)
        self.history_manager.add_entry(
            self.current_text, summary, keywords, algorithm, length, compression
        )

        # Reload history if on history page
        if self.current_page == "history":
            self._load_history_items()

    def _update_analysis(self):
        # Highlighted text
        from sumy.parsers.plaintext import PlaintextParser
        from sumy.nlp.tokenizers import Tokenizer

        parser = PlaintextParser.from_string(self.current_text, Tokenizer("english"))
        summary_sentences = []

        # Get summary sentences (simplified)
        algorithm = self.algorithm_var.get().lower()
        summarizer = self.summarizer.summarizers[algorithm]

        if self.length_var.get() == "short":
            count = 2
        elif self.length_var.get() == "medium":
            count = 4
        else:
            count = 6

        summary_sentences = list(summarizer(parser.document, count))

        highlighted = TextUtils.highlight_sentences(self.current_text, summary_sentences)

        self.highlighted_text.delete("1.0", tk.END)
        self.highlighted_text.insert("1.0", highlighted)

        # Configure highlighting
        self.highlighted_text.tag_configure("highlight", background="#1f6aa5", foreground="white")
        # Simple highlighting - in real app, would need better parsing

        # Update stats
        orig_words = TextUtils.count_words(self.current_text)
        summ_words = TextUtils.count_words(self.current_summary)
        compression = TextUtils.calculate_compression_ratio(self.current_text, self.current_summary)
        orig_time = UIUtils.format_time(TextUtils.estimate_reading_time(self.current_text))
        summ_time = UIUtils.format_time(TextUtils.estimate_reading_time(self.current_summary))

        self.analysis_stats_label.configure(
            text=f"Original: {orig_words} words ({orig_time}) | Summary: {summ_words} words ({summ_time}) | Reduction: {UIUtils.format_percentage(compression)}"
        )

        self.summary_stats_label.configure(
            text=f"Reading time: {summ_time} | Compression: {UIUtils.format_percentage(compression)}"
        )

    def _finish_processing(self):
        self.is_processing = False
        self.generate_btn.configure(state="normal", text="🚀 Generate")

    def _show_error(self, error_msg):
        messagebox.showerror("Error", f"Summarization failed: {error_msg}")

    def _copy_summary(self):
        if self.current_summary:
            pyperclip.copy(self.current_summary)
            messagebox.showinfo("Success", "Summary copied to clipboard!")

    def save_summary(self):
        if not self.current_summary:
            messagebox.showwarning("Warning", "No summary to save.")
            return

        file_path = filedialog.asksaveasfilename(
            defaultextension=".txt",
            filetypes=[("Text files", "*.txt")]
        )
        if not file_path:
            return

        try:
            with open(file_path, "w", encoding="utf-8") as f:
                f.write(self.current_summary)
            messagebox.showinfo("Success", "Summary saved successfully!")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to save file: {str(e)}")

    def _load_history_items(self):
        # Clear existing items
        for widget in self.history_frame.winfo_children():
            widget.destroy()

        history = self.history_manager.get_history()

        if not history:
            no_history = ctk.CTkLabel(
                self.history_frame,
                text="No history yet. Generate some summaries first!",
                font=ctk.CTkFont(size=14)
            )
            no_history.pack(pady=50)
            return

        for i, entry in enumerate(history):
            item_frame = ctk.CTkFrame(self.history_frame)
            item_frame.pack(fill="x", padx=10, pady=5)

            # Header
            header = ctk.CTkFrame(item_frame, fg_color="transparent")
            header.pack(fill="x", padx=10, pady=(10, 5))

            timestamp = entry['timestamp'][:19].replace('T', ' ')
            info = f"{timestamp} | {entry['algorithm'].upper()} | {entry['length']} | {entry['compression_ratio']:.1f}% reduction"
            info_label = ctk.CTkLabel(
                header,
                text=info,
                font=ctk.CTkFont(size=10, weight="bold")
            )
            info_label.pack(side="left")

            # Buttons
            btn_frame = ctk.CTkFrame(header, fg_color="transparent")
            btn_frame.pack(side="right")

            load_btn = ctk.CTkButton(
                btn_frame,
                text="📂 Load",
                command=lambda e=entry: self._load_history_entry(e),
                width=60,
                height=25
            )
            load_btn.pack(side="left", padx=(0, 5))

            delete_btn = ctk.CTkButton(
                btn_frame,
                text="🗑️",
                command=lambda idx=i: self._delete_history_entry(idx),
                width=30,
                height=25,
                fg_color="#dc3545"
            )
            delete_btn.pack(side="left")

            # Summary preview
            summary_preview = entry['summary'][:200] + "..." if len(entry['summary']) > 200 else entry['summary']
            summary_label = ctk.CTkLabel(
                item_frame,
                text=summary_preview,
                wraplength=600,
                justify="left",
                font=ctk.CTkFont(size=10)
            )
            summary_label.pack(anchor="w", padx=10, pady=(0, 10))

    def _load_history_entry(self, entry):
        self.current_text = entry['original_text']
        self.text_input.delete("1.0", tk.END)
        self.text_input.insert("1.0", self.current_text)
        self._update_word_count()

        # Switch to main page
        self._show_page("main")

        # Update algorithm and length
        self.algorithm_var.set(entry['algorithm'])
        self.length_var.set(entry['length'])

        # Load results
        self._update_results(
            entry['summary'],
            entry['keywords'],
            [],  # frequencies not stored
            entry['algorithm'],
            entry['length']
        )

    def _delete_history_entry(self, index):
        self.history_manager.delete_entry(index)
        self._load_history_items()

    def _clear_history(self):
        if messagebox.askyesno("Confirm", "Clear all history?"):
            self.history_manager.clear_history()
            self._load_history_items()


