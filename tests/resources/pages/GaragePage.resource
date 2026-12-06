*** Settings ***
Documentation       Page Object: widok „Garage” (/Home).
Resource            ../common.resource


*** Variables ***
${GARAGE_CONTAINER}         css:#garage-tab-pane #garageContainer
${GARAGE_ADD_TILE}          css:#garageContainer .garage-item-add .card
${GARAGE_ITEMS}             css:#garageContainer .garage-item


*** Keywords ***
Open Garage
    [Documentation]    Otwiera widok „Garage” i czeka na doładowanie listy pojazdów (AJAX /Home/Garage).
    Go To    ${BASE_URL}/Home
    Wait Until Element Is Visible    ${GARAGE_ADD_TILE}
    Wait For Ajax To Finish

Garage Add Tile Should Be Visible
    Element Should Be Visible    ${GARAGE_ADD_TILE}

Click Add Vehicle Tile
    Click Element    ${GARAGE_ADD_TILE}

Get Vehicle Tile Locator
    [Documentation]    Lokator kafelka pojazdu po roku, marce, modelu i identyfikatorze (numerze rejestracyjnym).
    [Arguments]    ${year}    ${make}    ${model}    ${plate}
    ${locator}=    Catenate    SEPARATOR=
    ...    xpath://div[contains(concat(' ', normalize-space(@class), ' '), ' garage-item ')]
    ...    [.//small[contains(@class,'garage-item-year') and normalize-space()='${year}']]
    ...    [.//h5[normalize-space()='${make}']]
    ...    [.//h5[normalize-space()='${model}']]
    ...    [.//small[contains(@class,'card-text') and normalize-space()='${plate}']]
    RETURN    ${locator}

Garage Should Show Vehicle Tile
    [Arguments]    ${year}    ${make}    ${model}    ${plate}
    ${tile}=    Get Vehicle Tile Locator    ${year}    ${make}    ${model}    ${plate}
    Wait Until Element Is Visible    ${tile}

Garage Should Not Show Vehicle With Plate
    [Arguments]    ${plate}
    Wait Until Page Does Not Contain Element
    ...    xpath://div[contains(concat(' ', normalize-space(@class), ' '), ' garage-item ')][.//small[contains(@class,'card-text') and normalize-space()='${plate}']]

Open Vehicle From Garage Tile
    [Arguments]    ${year}    ${make}    ${model}    ${plate}
    ${tile}=    Get Vehicle Tile Locator    ${year}    ${make}    ${model}    ${plate}
    Click Element    ${tile}
    Wait Until Location Path Is    /Vehicle/Index
    Wait For Ajax To Finish
