*** Settings ***
Documentation       Page Object: widok pojazdu (/Vehicle/Index) – nagłówek, nawigacja między zakładkami, „Dashboard”.
Resource            ../common.resource


*** Variables ***
${VEHICLE_HEADER}               css:span[onclick^='editVehicle'] span.lead
${VEHICLE_EDIT_LINK}            css:span[onclick^='editVehicle']
${VEHICLE_SEARCH_TAB}           css:#vehicleTab > li > button#search-tab
${DASHBOARD_LAST_ODOMETER}      xpath://div[@id='report-tab-pane']//span[contains(@class,'text-secondary') and normalize-space()='Last Reported Odometer Reading']/preceding-sibling::span[contains(@class,'lead')]
${DASHBOARD_AVERAGE_ECONOMY}    xpath://div[@id='report-tab-pane']//span[contains(@class,'text-secondary') and normalize-space()='Average Fuel Economy']/preceding-sibling::span[contains(@class,'lead')]


*** Keywords ***
Open Vehicle Page
    [Documentation]    ${tab}: report, gas, reminder, servicerecord, plan, notes, odometer.
    [Arguments]    ${vehicle_id}    ${tab}=report
    Go To    ${BASE_URL}/Vehicle/Index?vehicleId=${vehicle_id}&tab=${tab}
    Wait Until Vehicle Tab Is Loaded    ${tab}

Wait Until Vehicle Tab Is Loaded
    [Arguments]    ${tab}
    Wait Until Element Is Visible    css:#${tab}-tab-pane.active
    Wait For Ajax To Finish
    Wait Until Page Contains Element    css:#${tab}-tab-pane.active > *

Switch To Vehicle Tab
    [Arguments]    ${tab}
    Click Button    css:#vehicleTab > li > button#${tab}-tab
    Wait Until Vehicle Tab Is Loaded    ${tab}

Vehicle Header Should Contain
    [Arguments]    ${title}    ${plate}
    Wait Until Element Is Visible    ${VEHICLE_HEADER}
    Element Should Contain    ${VEHICLE_HEADER}    ${title}
    Element Should Contain    ${VEHICLE_HEADER}    ${plate}

Open Edit Vehicle Modal From Header
    Click Element    ${VEHICLE_EDIT_LINK}

Reload Vehicle Page
    Reload Page
    Wait For Ajax To Finish
    Wait Until Element Is Visible    ${VEHICLE_HEADER}

Open Global Search
    Click Button    ${VEHICLE_SEARCH_TAB}

Get Dashboard Last Reported Odometer
    Wait Until Element Is Visible    ${DASHBOARD_LAST_ODOMETER}
    ${text}=    Get Text    ${DASHBOARD_LAST_ODOMETER}
    RETURN    ${text}

Get Dashboard Average Fuel Economy
    Wait Until Element Is Visible    ${DASHBOARD_AVERAGE_ECONOMY}
    ${text}=    Get Text    ${DASHBOARD_AVERAGE_ECONOMY}
    RETURN    ${text}
