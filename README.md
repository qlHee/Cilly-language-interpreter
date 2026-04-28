# Cilly语言解释器 - 图形化界面版

本项目实现了一个带图形化界面的Cilly语言解释器，基于Python开发，支持：

- **交互式代码编辑与运行**
- **闭包、递归、数组、对象**等高级语言特性
- **内嵌Turtle绘图画布**，支持可视化编程
- **一键加载示例代码**，便于学习和演示

## 环境要求

- Python 3.8+
- tkinter
- turtle

## 运行方式

```bash
python3 cilly_gui.py
```

### 快捷键

| 快捷键 | 功能 |
|--------|------|
| Ctrl+Enter | 运行代码 |
| Ctrl+O | 打开文件 |
| Ctrl+S | 保存文件 |

## Cilly语言语法

### 变量声明
```javascript
var x = 10;
var name = "hello";
var arr = [1, 2, 3];
```

### 函数定义
```javascript
fun add(a, b) {
    return a + b;
}

// 匿名函数
var square = fun(x) { return x * x; };
```

### 控制结构
```javascript
// 条件语句
if (x > 0) {
    print("positive");
} else {
    print("non-positive");
}

// 循环语句
while (i < 10) {
    print(i);
    i = i + 1;
}
```

### 数组与对象
```javascript
// 数组
var arr = [1, 2, 3];
print(arr[0]);
arr[1] = 100;

// 对象
var person = {
    name: "张三",
    age: 20,
    greet: fun() {
        print("Hello, I am", name);
    }
};
print(person.name);
person.greet();
```

### Turtle绘图函数

| 函数 | 说明 |
|------|------|
| `forward(d)` | 前进d像素 |
| `backward(d)` | 后退d像素 |
| `left(a)` | 左转a度 |
| `right(a)` | 右转a度 |
| `penup()` | 抬笔 |
| `pendown()` | 落笔 |
| `goto(x, y)` | 移动到坐标(x,y) |
| `color(c)` | 设置颜色 |
| `speed(s)` | 设置速度(0最快) |
| `circle(r)` | 画半径为r的圆 |
| `rand(n)` | 返回0-n之间的随机整数 |

## 示例代码

### 闭包计数器
```javascript
fun mk_counter(i) {
    return fun() {
        i = i + 1;
        return i;
    };
}

var c1 = mk_counter(0);
print(c1(), c1(), c1());  // 输出: 1 2 3
```

### 递归阶乘
```javascript
fun fact(n) {
    if (n < 1)
        return 1;
    else
        return n * fact(n - 1);
}
print(fact(10));  // 输出: 3628800
```

### 分形树
```javascript
speed(0);
penup();
goto(0, -150);
pendown();
left(90);

fun tree(len) {
    if (len < 5) return;
    forward(len);
    right(25);
    tree(len * 0.75);
    left(50);
    tree(len * 0.75);
    right(25);
    backward(len);
}

tree(80);
```

## 文件结构

```
├── cilly_gui.py          # 主程序（解释器+图形界面）
├── examples/             # 示例代码目录
│   ├── 01_closure.cilly      # 闭包示例
│   ├── 02_recursion.cilly    # 递归示例
│   ├── 03_array_object.cilly # 数组对象示例
│   ├── 04_square.cilly       # 画正方形
│   ├── 05_polygon.cilly      # 画多边形
│   └── 06_tree.cilly         # 分形树
├── 设计文档.md            # 技术设计说明
└── README.md             # 本说明文档
```
