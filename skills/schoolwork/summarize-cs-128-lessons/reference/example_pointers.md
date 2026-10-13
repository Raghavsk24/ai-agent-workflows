<!-- Example in-depth draft for the Pointers lesson: 24,882 characters of lesson text, target 8,294.
Sections: Objects and their addresses · A pointer holds an address · The base type of a pointer · One symbol, two roles · The null pointer · Reseating and assigning through a pointer · Pointers to structs and class objects · Pointers and const · Passing an object by pointer · Pointers to elements · Choosing a parameter form -->

## Objects and their addresses

- An object is a region of memory that holds a value, and its type determines how that value is interpreted
- Memory is a sequence of bytes, each identified by a number called its **address**. An object occupies one or more consecutive bytes, and its address is the address of its first byte

{{FIGURE 1}}

- The unary `&` operator, called the **address-of operator**, produces the address of its operand
    - If `score` is an `int` holding `4`, reading `score` yields `4`, while `&score` produces the address where `score` is stored
- The address is determined when the program runs, so printing `&score` typically shows a different address on each run

{{FIGURE 2}}

## A pointer holds an address

- The address that `&score` produces is a value, and a value can be stored in an object. A **pointer** is an object whose value is an address

```cpp
int score = 4;
int* score_ptr = &score;
```

- `score_ptr` is a pointer to `int`. Because `score_ptr` holds the address of `score`, we say that `score_ptr` **points to** `score`
- The type `int*` is a **compound type** because it is constructed from another type. A declarator containing `*` gives its name the type pointer to the base type
    - Similarly, `double*` is a pointer to `double` and `std::string*` is a pointer to `std::string`
    - The pointer holds an address, and its base type records the type of object expected at that address
- A pointer is itself an object with its own address: `score_ptr` produces the address of `score`, while `&score_ptr` produces the address of `score_ptr`
- A pointer is a second object holding an address, while a reference is another name for the same object

{{FIGURE 3}}

{{FIGURE 4}}

- The `*` applies to a single declarator, not to the base type: in `int* first = &count, second = count;`, only `first` is a pointer and `second` is an `int`

## The base type of a pointer

- An address identifies only an object's first byte. The base type of a pointer determines how many bytes make up the object at that address and how they are interpreted
- The `sizeof` operator produces the number of bytes that an object of a given type occupies
    - The C++ standard fixes `sizeof(char)` at `1` and leaves the sizes of `int`, `double`, and the pointer types to the implementation
    - For Clang compiling for 64-bit Linux, `sizeof(int)` is `4`, `sizeof(double)` is `8`, and `sizeof(int*)` and `sizeof(double*)` are both `8`
- The unary `*` operator, called the **dereference operator**, applies to a pointer and produces the object that the pointer points to
    - Because the base type of `score_ptr` is `int`, reading `*score_ptr` reads the four bytes that begin at the stored address and interprets them as an `int`
    - Assigning to `*score_ptr` writes an `int` into those bytes. The result is the object `score` itself, not a copy of its value

```cpp
#include <iostream>

int main() {
  int score = 4;
  int* score_ptr = &score;
  *score_ptr = 3;
  int copy = *score_ptr;
  *score_ptr = 2;
  std::cout << score << " " << copy << std::endl;
  return 0;
}
```

- Line 7 initializes `copy` with the value of `score` at that moment, `3`. `copy` is a separate `int`, so the assignment on line 8 changes `score` to `2` and leaves `copy` unchanged. Neither assignment changes `score_ptr`
- The compiler checks base types, so `double* where = &count;` with an `int count` does not compile

## One symbol, two roles

- In a declarator, `*` and `&` are declarator operators that construct a compound type; in an expression, they are the dereference and address-of operators

| Symbol | In a declarator | In an expression, one operand |
|---|---|---|
| `*` | Pointer to: `int* where` | Dereference: `*where` |
| `&` | Reference to: `int& alias` | Address-of: `&count` |

- In `void Scale(int* amount);` the `*` is a declarator operator, while in the call `Scale(&count);` the `&` is the address-of operator

## The null pointer

- The literal `nullptr` represents the **null pointer**, the pointer value that points to no object. It can initialize, or be assigned to, a pointer of any base type

```cpp
#include <iostream>

int main() {
  int* score_ptr;
  std::cout << *score_ptr << std::endl;
  return 0;
}
```

- A pointer declared without an initializer, such as `int* score_ptr;`, has an indeterminate value, and using it in any way, including dereferencing it, has undefined behavior
    - Clang reports `variable 'score_ptr' is uninitialized when used here`, the course's flags make that warning an error, and Clang suggests initializing the variable with `= nullptr`
- Comparing a pointer with `nullptr` determines whether it is null

```cpp
if (score_ptr != nullptr) {
  std::cout << *score_ptr << std::endl;
}
```

- A pointer also converts implicitly to `bool` (`false` for the null pointer), so `if (score_ptr)` performs the same test
- Dereferencing a null pointer has undefined behavior, because a null pointer points to no object

```cpp
#include <iostream>

int main() {
  int* score_ptr = nullptr;
  std::cout << *score_ptr << std::endl;
  return 0;
}
```

- It compiles without a warning, even under the course's flags; under the course's sanitizers, execution stops with `runtime error: load of null pointer of type 'int'`

## Reseating and assigning through a pointer

- Assigning a new address to a non-`const` pointer changes which object it points to, which is called **reseating** the pointer
- Assigning through the pointer with `*` changes the object it points to and leaves the pointer unchanged

```cpp
#include <iostream>

int main() {
  int home = 3;
  int away = 4;
  int* posted = &home;
  posted = &away;
  *posted = 2;
  std::cout << home << " " << away << std::endl;
  return 0;
}
```

- Line 7 reseats `posted` to `away`, so the assignment through `*posted` on line 8 changes `away`, not `home`
- A reference cannot be reseated: initialization binds it to one object for its lifetime, so with `int& posted = home;`, `posted = away;` copies the value of `away` into `home`
- Comparing two pointers with `==` compares the addresses they hold, not the values of the objects they point to
    - If `left_ptr` and `right_ptr` point to two distinct `int` objects holding `2`, `left_ptr == right_ptr` is `false` while `*left_ptr == *right_ptr` is `true`

## Pointers to structs and class objects

- The base type of a pointer can be a struct or class type

```cpp
struct Reading {
  std::string sensor;
  int value = 0;
};
```

- If `latest` is a `Reading`, `&latest` has type `Reading*`, and dereferencing a pointer initialized with it produces the whole `Reading` object

```cpp
Reading latest = {.sensor = "attic", .value = 3};
Reading* current = &latest;
(*current).value = 4;
```

- The `->` operator performs **member access through a pointer**: `current->value` means `(*current).value`
- The parentheses in `(*current).value` are required. The member access operator `.` has higher precedence than unary `*`, so `*current.value` is parsed as `*(current.value)`
    - That expression accesses a member of the pointer, and a pointer has no members, so it does not compile
- Member functions are called through a pointer the same way: if `unit` points to a `Thermostat`, `unit->Target()` calls `Target` on that object

## Pointers and const

- Either the pointer itself or the object it points to can be `const`: a `const` written before the `*` is part of the base type, and a `const` after the `*` applies to the pointer

```cpp
int level = 3;
int other = 4;
const int* reader = &level;
int* const fixed = &level;
```

- On line 3, `reader` is a pointer to `const int`, called a **pointer to `const`**
- On line 4, `fixed` is a `const` pointer to `int`, called a **`const` pointer**
- `const int* const both = &level;` is a `const` pointer to a `const int`

| How `reader` is declared | Assign through the pointer | Reseat the pointer |
|---|---|---|
| `int* reader` | ok | ok |
| `const int* reader`: pointer to `const` | no | ok |
| `int* const reader`: `const` pointer | ok | no |

- A pointer to `const` restricts only the operations performed through it; `level` can still be assigned through its own name

## Passing an object by pointer

- A function can reach an object in its caller through a pointer parameter: the parameter is a pointer and the argument is an address. The pointer is passed by value, so the function receives its own copy of the address

```cpp
void SubtractPenalty(int* score_ptr, int penalty) {
  *score_ptr = *score_ptr - penalty;
}
```

- The function call `SubtractPenalty(&team_score, kPenalty);` initializes `score_ptr` with the address of `team_score`, so the assignment on line 2 changes `team_score` itself
- Assigning through a pointer parameter changes the object in the caller. Assigning a new address to the parameter changes only the parameter, which is a copy
- The `&` in the argument makes the access visible where the function is called
- The C++ Core Guidelines and the Google C++ Style Guide pass by reference an object the function must modify, and use a pointer parameter when passing no object is acceptable, since a pointer can hold `nullptr` and a reference cannot

```cpp
int Total(const std::vector<int>& points, int* largest) {
  int sum = 0;
  int best = 0;
  for (int point : points) {
    sum += point;
    if (point > best) {
      best = point;
    }
  }
  if (largest != nullptr) {
    *largest = best;
  }
  return sum;
}
```

- `largest` is an optional result: `Total(points, &largest)` stores the largest point, and `Total(points, nullptr)` stores nothing. The test on line 10 is required, or that call would dereference the null pointer

## Pointers to elements

- A vector element is an object, so a search function can return a pointer to the matching element, or `nullptr` if none matches

```cpp
int* FirstBelow(std::vector<int>& readings, int limit) {
  for (int& reading : readings) {
    if (reading < limit) {
      return &reading;
    }
  }
  return nullptr;
}
```

- On line 2, `reading` is a reference to the current element, so `&reading` on line 4 is the address of the element itself
- A pointer is valid only while the object it points to exists. A pointer whose object's lifetime has ended is a **dangling pointer**, and dereferencing it has undefined behavior
    - Comparing a dangling pointer with `nullptr` does not detect it, because it still holds an address
- An element variable declared `int reading`, rather than `int& reading`, is a separate `int` initialized with a copy of the element, and its lifetime ends with each iteration, so a pointer to it dangles after the loop
- The lifetime of a local declared inside a block ends at the closing brace

```cpp
int* reading_ptr = nullptr;
{
  int reading = 3;
  reading_ptr = &reading;
}
```

- After line 5, `reading_ptr` holds the address of `reading`, and `reading` no longer exists
- When `push_back` adds an element to a vector whose memory is full, the vector moves its elements to new memory, so a pointer to an old element dangles; `erase` has a similar effect

## Choosing a parameter form

- The parameter form depends on (1) whether the function modifies the argument and (2) whether passing no object is acceptable
    - For an input parameter of a primitive type such as `int`, `double`, `char`, or `bool`, pass by value
    - For an input string or container the function only reads, use a reference to `const`
    - When the function must modify an existing argument, use a non-`const` reference parameter
    - When passing no object is acceptable, use a pointer parameter and compare it with `nullptr` before dereferencing it; use a pointer to `const` if the function only reads the object
