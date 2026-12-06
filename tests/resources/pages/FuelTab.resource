*** Settings ***
Documentation       Page Object: zakładka „Fuel” pojazdu i modal „Add New Gas Record”.
Resource            ../common.resource


*** Variables ***
${GAS_MODAL_ID}                 gasRecordModal
${GAS_ADD_BUTTON}               xpath://div[@id='gas-tab-pane']//button[normalize-space()='Add Gas Record']
${GAS_COUNT_BADGE}              css:#gas-tab-pane span[data-aggregate-type='count']
${GAS_AVERAGE_LABEL}            css:#gas-tab-pane #averageFuelMileageLabel
${GAS_TOTAL_DISTANCE_LABEL}     css:#gas-tab-pane #totalDistanceLabel
${GAS_TOTAL_FUEL_LABEL}         css:#gas-tab-pane #totalFuelConsumedLabel
${GAS_TABLE_ROWS}               xpath://div[@id='gas-tab-pane']//tbody/tr[@data-rowid]
${GAS_DATE}                     css:#gasRecordModal #gasRecordDate
${GAS_ODOMETER}                 css:#gasRecordModal #gasRecordMileage
${GAS_FUEL}                     css:#gasRecordModal #gasRecordGallons
${GAS_COST}                     css:#gasRecordModal #gasRecordCost
${GAS_FILL_TO_FULL}             css:#gasRecordModal #gasIsFillToFull
${GAS_MISSED}                   css:#gasRecordModal #gasIsMissed
${GAS_SAVE_BUTTON}              xpath://div[@id='gasRecordModal']//div[contains(@class,'modal-footer')]//button[normalize-space()='Add New Gas Record']
${GAS_CANCEL_BUTTON}            xpath://div[@id='gasRecordModal']//div[contains(@class,'modal-footer')]//button[normalize-space()='Cancel']


*** Keywords ***
Fuel Tab Should Be Displayed
    Wait Until Element Is Visible    ${GAS_ADD_BUTTON}

Get Gas Record Count
    Wait Until Element Is Visible    ${GAS_COUNT_BADGE}
    ${text}=    Get Text    ${GAS_COUNT_BADGE}
    Should Start With    ${text}    \# of Gas Records:
    ${count}=    Convert Ui Number    ${text}
    ${count}=    Convert To Integer    ${count}
    RETURN    ${count}

Gas Record Count Should Be
    [Arguments]    ${expected}
    ${count}=    Get Gas Record Count
    Should Be Equal As Integers    ${count}    ${expected}

Open Add Gas Record Modal
    Click Button    ${GAS_ADD_BUTTON}
    Wait Until Modal Is Open    ${GAS_MODAL_ID}
    Element Should Contain    css:#gasRecordModal .modal-title    Add New Gas Record

Gas Date Field Should Contain App Date
    [Arguments]    ${offset_days}=0
    ${value}=    Get Value    ${GAS_DATE}
    Ui Date Should Be App Date    ${value}    ${offset_days}

Fill Gas Record Form
    [Arguments]    ${odometer}    ${fuel}    ${cost}    ${fill_to_full}=${True}    ${missed}=${False}
    Type Into Field    ${GAS_ODOMETER}    ${odometer}
    Type Into Field    ${GAS_FUEL}    ${fuel}
    Type Into Field    ${GAS_COST}    ${cost}
    Set Checkbox State    ${GAS_FILL_TO_FULL}    ${fill_to_full}
    Set Checkbox State    ${GAS_MISSED}    ${missed}

Submit Gas Record Form
    Click Button    ${GAS_SAVE_BUTTON}

Close Gas Record Modal
    Click Button    ${GAS_CANCEL_BUTTON}
    Wait Until Modal Is Closed    ${GAS_MODAL_ID}

Get Gas Row Locator By Index
    [Arguments]    ${index}
    RETURN    xpath:(//div[@id='gas-tab-pane']//tbody/tr[@data-rowid])[${index}]

Get Gas Cell Text
    [Arguments]    ${index}    ${column}
    ${row}=    Get Gas Row Locator By Index    ${index}
    ${text}=    Get Text    ${row}/td[@data-column='${column}']
    RETURN    ${text.strip()}

Gas Row Should Have Values
    [Arguments]    ${index}    ${odometer}    ${fuel}    ${cost}
    ${odometer_text}=    Get Gas Cell Text    ${index}    odometer
    ${fuel_text}=    Get Gas Cell Text    ${index}    consumption
    ${cost_text}=    Get Gas Cell Text    ${index}    cost
    Ui Number Should Be    ${odometer_text}    ${odometer}
    Ui Number Should Be    ${fuel_text}    ${fuel}
    Ui Number Should Be    ${cost_text}    ${cost}

Get Fuel Economy Column Values
    ${rows}=    Get Element Count    ${GAS_TABLE_ROWS}
    ${values}=    Create List
    FOR    ${index}    IN RANGE    1    ${rows + 1}
        ${text}=    Get Gas Cell Text    ${index}    fueleconomy
        Append To List    ${values}    ${text}
    END
    RETURN    ${values}

Get Fuel Label Text
    [Arguments]    ${locator}
    Wait Until Element Is Visible    ${locator}
    ${text}=    Get Text    ${locator}
    RETURN    ${text}
