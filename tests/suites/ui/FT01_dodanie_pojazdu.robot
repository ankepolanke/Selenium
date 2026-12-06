*** Settings ***
Documentation       FT-01: Dodanie pojazdu z kompletem poprawnych danych.
...                 Technika: podział na klasy równoważności (klasa poprawna), testowanie CRUD (Create).
...                 Poziom: testowanie systemowe. Powiązane funkcje: F01, F09.
Resource            ../../resources/pages/GaragePage.resource
Resource            ../../resources/pages/VehicleModal.resource
Resource            ../../resources/pages/VehiclePage.resource
Resource            ../../resources/api.resource
Suite Setup         FT-01 Suite Setup
Suite Teardown      FT-01 Suite Teardown
Test Tags           FT-01    F01    F09    ui    priorytet-wysoki


*** Test Cases ***
FT-01 Dodanie pojazdu z kompletem poprawnych danych
    Open Garage
    Garage Add Tile Should Be Visible
    Click Add Vehicle Tile
    Add Vehicle Modal Should Be Open With Empty Fields
    Fill Vehicle Form    ${FT01_VEHICLE}[year]    ${FT01_VEHICLE}[make]    ${FT01_VEHICLE}[model]    ${FT01_VEHICLE}[plate]
    Vehicle Form Should Contain    ${FT01_VEHICLE}[year]    ${FT01_VEHICLE}[make]    ${FT01_VEHICLE}[model]    ${FT01_VEHICLE}[plate]
    Vehicle Form Should Have No Invalid Fields
    Submit Add Vehicle Form
    Wait Until Modal Is Closed    ${ADD_VEHICLE_MODAL_ID}
    Garage Should Show Vehicle Tile    ${FT01_VEHICLE}[year]    ${FT01_VEHICLE}[make]    ${FT01_VEHICLE}[model]    ${FT01_VEHICLE}[plate]
    Open Vehicle From Garage Tile    ${FT01_VEHICLE}[year]    ${FT01_VEHICLE}[make]    ${FT01_VEHICLE}[model]    ${FT01_VEHICLE}[plate]
    Vehicle Header Should Contain    ${FT01_VEHICLE}[year] ${FT01_VEHICLE}[make] ${FT01_VEHICLE}[model]    ${FT01_VEHICLE}[plate]
    Vehicle Should Exist Exactly Once Via Api    ${FT01_VEHICLE}[plate]    ${FT01_VEHICLE}[year]
    ...    ${FT01_VEHICLE}[make]    ${FT01_VEHICLE}[model]


*** Keywords ***
FT-01 Suite Setup
    Prepare Main Instance
    Create Api Session
    Delete Vehicles With Plate    ${FT01_VEHICLE}[plate]
    Open Application Browser

FT-01 Suite Teardown
    Delete Vehicles With Plate    ${FT01_VEHICLE}[plate]
    Close Application Browser
