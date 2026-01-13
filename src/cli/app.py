import click
from rich.console import Console
from rich.panel import Panel
from rich.markdown import Markdown
from rich.table import Table
from src.query.processor import QueryProcessor
from src.query.retriever import Retriever
from src.query.reranker import get_reranker
from src.query.generator import ResponseGenerator
from src.utils.logger import get_logger

console = Console()
logger = get_logger(__name__)

class APICli:
    def __init__(self):
        self.processor = QueryProcessor()
        self.retriever = Retriever()
        self.reranker = get_reranker()
        self.generator = ResponseGenerator()
    
    def search(self, query: str):
        """Execute search pipeline"""
        try:
            # Process query
            with console.status("[bold green]Processing query..."):
                processed_query = self.processor.process(query)
            
            # Retrieve
            with console.status("[bold green]Searching APIs..."):
                results = self.retriever.retrieve(processed_query)
            
            if not results:
                console.print("[yellow]No results found.[/yellow]")
                return
            
            # Rerank
            with console.status("[bold green]Reranking results..."):
                reranked = self.reranker.rerank(query, results)
            
            # Generate response
            with console.status("[bold green]Generating response..."):
                response = self.generator.generate(query, processed_query, reranked)
            
            # Display
            self.display_response(response)
            
        except Exception as e:
            console.print(f"[red]Error: {e}[/red]")
            logger.error(f"Search failed: {e}", exc_info=True)
    
    def display_response(self, response):
        """Display formatted response"""
        # Main answer
        console.print(Panel(
            Markdown(response.answer),
            title=f"Results (Confidence: {response.confidence})",
            border_style="green"
        ))
        
        # Results table
        if response.results:
            table = Table(title="Top Matches", show_header=True)
            table.add_column("#", style="cyan")
            table.add_column("Service", style="magenta")
            table.add_column("Score", style="green")
            table.add_column("Details", style="yellow")
            
            for i, result in enumerate(response.results, 1):
                details = ""
                if result['type'] == 'endpoint':
                    details = f"{result['method']} {result['path']}"
                else:
                    details = f"Domain: {result.get('domain', 'N/A')}"
                
                table.add_row(
                    str(i),
                    result['service_name'],
                    f"{result['score']:.3f}",
                    details
                )
            
            console.print(table)

@click.group()
def cli():
    """API Discovery CLI"""
    pass

@cli.command()
@click.argument('query')
def search(query: str):
    """Search for APIs"""
    app = APICli()
    app.search(query)

@cli.command()
def interactive():
    """Interactive search mode"""
    app = APICli()
    console.print("[bold green]API Discovery - Interactive Mode[/bold green]")
    console.print("Type 'exit' to quit\\n")
    
    while True:
        query = console.input("[bold cyan]Search:[/bold cyan] ")
        if query.lower() in ['exit', 'quit', 'q']:
            break
        
        if query.strip():
            app.search(query)
            console.print()

if __name__ == '__main__':
    cli()