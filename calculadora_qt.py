import sys
import ast
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QGridLayout,
    QLineEdit, QPushButton, QVBoxLayout, QAction, QMessageBox
)
from PyQt5.QtGui import QFont
from PyQt5.QtCore import Qt


# --- Avaliador seguro de expressões aritméticas ---
# Usamos ast para analisar a expressão e permitir apenas operadores/ nós seguros.
class SafeEval(ast.NodeVisitor):
    """
    Classe que visita o AST (Abstract Syntax Tree) e calcula o resultado
    apenas para operações seguras: BinOp (+ - * / ** %), UnaryOp (+ -),
    números e parêntesis.
    """
    def visit(self, node):
        if isinstance(node, ast.Expression):
            return self.visit(node.body)
        elif isinstance(node, ast.BinOp):
            left = self.visit(node.left)
            right = self.visit(node.right)
            return self._eval_binop(node.op, left, right)
        elif isinstance(node, ast.UnaryOp):
            operand = self.visit(node.operand)
            return self._eval_unaryop(node.op, operand)
        elif isinstance(node, ast.Num):  # Python <3.8
            return node.n
        elif isinstance(node, ast.Constant):  # Python 3.8+
            if isinstance(node.value, (int, float)):
                return node.value
            raise ValueError("Constante não numérica não é permitida")
        elif isinstance(node, ast.Call):
            raise ValueError("Chamadas a funções não são permitidas")
        else:
            raise ValueError(f"Nó não permitido: {type(node).__name__}")

    def _eval_binop(self, op, left, right):
        if isinstance(op, ast.Add):
            return left + right
        if isinstance(op, ast.Sub):
            return left - right
        if isinstance(op, ast.Mult):
            return left * right
        if isinstance(op, ast.Div):
            return left / right
        if isinstance(op, ast.Mod):
            return left % right
        if isinstance(op, ast.Pow):
            return left ** right
        # outros operadores não permitidos
        raise ValueError(f"Operador não permitido: {type(op).__name__}")

    def _eval_unaryop(self, op, operand):
        if isinstance(op, ast.UAdd):
            return +operand
        if isinstance(op, ast.USub):
            return -operand
        raise ValueError(f"Operador unário não permitido: {type(op).__name__}")


def avaliar_expressao(expr: str):
    """
    Avalia a expressão aritmética 'expr' de forma segura.
    Remove espaços, analisa o AST e usa SafeEval para calcular.
    """
    try:
        # substituições comuns (vírgula por ponto) para entrada em PT-PT
        expr = expr.replace(',', '.')
        tree = ast.parse(expr, mode='eval')
        evaluator = SafeEval()
        return evaluator.visit(tree)
    except ZeroDivisionError:
        raise
    except Exception as e:
        raise ValueError("Expressão inválida") from e


# --- Interface da calculadora ---
class Calculadora(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Calculadora — PyQt")
        self.setFixedSize(320, 420)  # tamanho fixo simples

        # Criar widgets principais
        self._criar_menu()
        self._criar_interface()

    def _criar_menu(self):
        # Menu principal
        menubar = self.menuBar()

        # Ficheiro -> Sair
        ficheiro_menu = menubar.addMenu("&Ficheiro")
        sair_action = QAction("Sair", self)
        sair_action.setShortcut("Ctrl+Q")
        sair_action.triggered.connect(self.close)
        ficheiro_menu.addAction(sair_action)

        # Editar -> Limpar
        editar_menu = menubar.addMenu("&Editar")
        limpar_action = QAction("Limpar", self)
        limpar_action.setShortcut("Ctrl+L")
        limpar_action.triggered.connect(self.limpar)
        editar_menu.addAction(limpar_action)

        # Ajuda -> Sobre
        ajuda_menu = menubar.addMenu("&Ajuda")
        sobre_action = QAction("Sobre", self)
        sobre_action.triggered.connect(self.mostrar_sobre)
        ajuda_menu.addAction(sobre_action)

    def _criar_interface(self):
        # Widget central e layout vertical
        central = QWidget(self)
        vlayout = QVBoxLayout()
        central.setLayout(vlayout)
        self.setCentralWidget(central)

        # Visor (campo de texto onde aparece a expressão / resultado)
        self.visor = QLineEdit()
        self.visor.setReadOnly(False)  # permitir edição com teclado
        self.visor.setAlignment(Qt.AlignRight)
        self.visor.setFont(QFont("Consolas", 18))
        self.visor.setFixedHeight(50)
        vlayout.addWidget(self.visor)

        # Grade de botões
        grid = QGridLayout()
        vlayout.addLayout(grid)

        # Definição dos botões (texto, linha, coluna, rowspan, colspan)
        botoes = [
            ('7', 0, 0), ('8', 0, 1), ('9', 0, 2), ('/', 0, 3),
            ('4', 1, 0), ('5', 1, 1), ('6', 1, 2), ('*', 1, 3),
            ('1', 2, 0), ('2', 2, 1), ('3', 2, 2), ('-', 2, 3),
            ('0', 3, 0), ('.', 3, 1), ('%', 3, 2), ('+', 3, 3),
            ('(', 4, 0), (')', 4, 1), ('^', 4, 2), ('=', 4, 3),
        ]

        for text, row, col in botoes:
            bot = QPushButton(text)
            bot.setFixedSize(70, 50)
            bot.setFont(QFont("Arial", 14))
            bot.clicked.connect(self._on_button_clicked)
            grid.addWidget(bot, row, col)

        # Botão Clear e Backspace em baixo
        limpar_bt = QPushButton("C")
        limpar_bt.setFixedSize(150, 40)
        limpar_bt.clicked.connect(self.limpar)
        grid.addWidget(limpar_bt, 5, 0, 1, 2)

        back_bt = QPushButton("←")
        back_bt.setFixedSize(150, 40)
        back_bt.clicked.connect(self.backspace)
        grid.addWidget(back_bt, 5, 2, 1, 2)

    # --- Slots / handlers ---
    def _on_button_clicked(self):
        sender = self.sender()
        texto = sender.text()
        if texto == '=':
            self.calcular()
        elif texto == '^':
            # convenção: ^ => potência (transformar para **)
            self.visor.insert('**')
        else:
            self.visor.insert(texto)

    def limpar(self):
        """Limpa todo o visor."""
        self.visor.clear()

    def backspace(self):
        """Apaga o último carácter do visor."""
        current = self.visor.text()
        self.visor.setText(current[:-1])

    def calcular(self):
        """Tenta avaliar a expressão actualmente no visor."""
        expr = self.visor.text().strip()
        if not expr:
            return
        try:
            # substituir caracteres comuns (se necessário)
            resultado = avaliar_expressao(expr)
            # mostrar resultado (usamos ponto decimal por compatibilidade)
            self.visor.setText(str(resultado))
        except ZeroDivisionError:
            QMessageBox.critical(self, "Erro", "Divisão por zero")
        except ValueError:
            QMessageBox.warning(self, "Erro", "Expressão inválida")
        except Exception:
            QMessageBox.critical(self, "Erro", "Erro desconhecido")

    def mostrar_sobre(self):
        """Mostra uma caixa com informação 'Sobre'."""
        texto = (
            "Calculadora PyQt\n"
            "Simples, com menu e botões.\n\n"
            "Permite operações: + - * / % ** (potência usando '^' no botão)\n"
            "Ponto decimal: '.' (também aceita ',')\n"
        )
        QMessageBox.information(self, "Sobre", texto)


# --- Execução da aplicação ---
def main():
    app = QApplication(sys.argv)
    janela = Calculadora()
    janela.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
