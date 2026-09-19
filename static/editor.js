/* =========================================================
   CONFIGURATION
========================================================= */

const ROWS = 7;
const COLUMNS = 52;


/* =========================================================
   STATE
========================================================= */

const pattern = [];

let brushMode = false;
let brushTone = 4;

let mouseDown = false;
let mouseButton = null;


/* =========================================================
   DOM
========================================================= */

const grid = document.getElementById("grid");

const clearButton = document.getElementById("clear-button");
const submitButton = document.getElementById("submit-button");

const brushToggle = document.getElementById("brush-toggle");
const toneButtons = document.querySelectorAll(".tone-button");


/* =========================================================
   CREATE PATTERN MATRIX
========================================================= */

for (let column = 0; column < COLUMNS; column++) {

    pattern[column] = [];

    for (let row = 0; row < ROWS; row++) {

        pattern[column][row] = 0;

    }

}


/* =========================================================
   CREATE GRID
========================================================= */

function createGrid() {

    grid.innerHTML = "";

    grid.style.gridTemplateColumns =
        `repeat(${COLUMNS}, 12px)`;


    for (let column = 0; column < COLUMNS; column++) {

        for (let row = 0; row < ROWS; row++) {

            const cell = document.createElement("div");

            cell.classList.add(
                "cell",
                "level-0"
            );

            cell.dataset.column = column;
            cell.dataset.row = row;
            cell.dataset.level = 0;


            /* Prevent browser right-click menu */

            cell.addEventListener("contextmenu", event => {

                event.preventDefault();

            });


            /* Mouse pressed on cell */

            cell.addEventListener("mousedown", event => {

                event.preventDefault();

                mouseDown = true;
                mouseButton = event.button;

                handleCellInput(cell, event.button);

            });


            /* Mouse dragged into cell */

            cell.addEventListener("mouseenter", () => {

                if (!mouseDown) {
                    return;
                }

                /*
                    Dragging only paints while
                    brush mode is active.

                    Right-drag always erases.
                */

                if (brushMode || mouseButton === 2) {

                    handleCellInput(
                        cell,
                        mouseButton
                    );

                }

            });


            grid.appendChild(cell);

        }

    }

}


/* =========================================================
   HANDLE INPUT
========================================================= */

function handleCellInput(cell, button) {

    /*
        RIGHT CLICK
        always erase
    */

    if (button === 2) {

        setCellLevel(cell, 0);

        return;

    }


    /*
        Ignore middle mouse button etc.
    */

    if (button !== 0) {
        return;
    }


    /*
        BRUSH MODE

        Paint selected tone directly.
    */

    if (brushMode) {

        setCellLevel(
            cell,
            brushTone
        );

        return;

    }


    /*
        NORMAL MODE

        Cycle:

        0 → 1
        1 → 2
        2 → 3
        3 → 4
        4 → 1

        Notice that left click NEVER
        returns to zero.
    */

    let currentLevel =
        Number(cell.dataset.level);


    let nextLevel;

    if (currentLevel === 0) {

        nextLevel = 1;

    } else {

        nextLevel =
            (currentLevel % 4) + 1;

    }


    setCellLevel(
        cell,
        nextLevel
    );

}


/* =========================================================
   SET CELL LEVEL
========================================================= */

function setCellLevel(cell, level) {

    const column =
        Number(cell.dataset.column);

    const row =
        Number(cell.dataset.row);


    cell.classList.remove(
        "level-0",
        "level-1",
        "level-2",
        "level-3",
        "level-4"
    );


    cell.classList.add(
        `level-${level}`
    );


    cell.dataset.level = level;

    pattern[column][row] = level;

}


/* =========================================================
   STOP DRAWING WHEN MOUSE RELEASED
========================================================= */

document.addEventListener("mouseup", () => {

    mouseDown = false;
    mouseButton = null;

});


/* =========================================================
   BRUSH TOGGLE
========================================================= */

brushToggle.addEventListener("change", () => {

    brushMode = brushToggle.checked;

});


/* =========================================================
   TONE SELECTOR
========================================================= */

toneButtons.forEach(button => {

    button.addEventListener("click", () => {

        brushTone =
            Number(button.dataset.tone);


        /*
            Remove selected appearance
            from every button.
        */

        toneButtons.forEach(btn => {

            btn.classList.remove("selected");

        });


        /*
            Highlight selected tone.
        */

        button.classList.add("selected");

    });

});


/* =========================================================
   CLEAR
========================================================= */

function clearGrid() {

    document
        .querySelectorAll(".cell")
        .forEach(cell => {

            setCellLevel(cell, 0);

        });

}


clearButton.addEventListener(
    "click",
    clearGrid
);


/* =========================================================
   SUBMIT
========================================================= */

submitButton.addEventListener("click", async () => {

    const response = await fetch("/save", {

        method: "POST",

        headers: {
            "Content-Type": "application/json"
        },

        body: JSON.stringify({
            matrix: pattern
        })

    });

    const result = await response.json();

    if (result.success) {
        console.log("Drawing saved!");
    }

});


/* =========================================================
   START
========================================================= */

createGrid();